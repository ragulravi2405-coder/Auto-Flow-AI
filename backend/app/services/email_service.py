from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.email import EmailModel, EmailStatus
from app.schemas.email import EmailAssignRequest, EmailCreate, EmailReplyDraftUpdate
from app.services.activity_service import ActivityService
from app.services.ai_service import AIService
from app.utils.validators import parse_object_id


class EmailService:
    """Service managing email ingestion, AI classification, reply drafting, and routing."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.collection = db[EmailModel.collection_name]
        self.ai = AIService()
        self.activity = ActivityService(db)

    async def create_email(
        self,
        payload: EmailCreate,
        actor_id: str,
        actor_name: str,
        auto_classify: bool = True,
    ) -> Dict[str, Any]:
        doc = EmailModel.build_document(
            subject=payload.subject,
            sender=str(payload.sender),
            body=payload.body,
            created_by=actor_id,
            department=payload.assigned_department,
        )
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        email_id = str(result.inserted_id)

        await self.activity.record(
            action="email_received",
            resource_type="email",
            resource_id=email_id,
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Email '{payload.subject}' received from {payload.sender}.",
        )

        from app.services.workflow_engine import WorkflowEngine

        engine = WorkflowEngine(self.db)
        await engine.evaluate_event(
            trigger_event="email_received",
            context={**EmailModel.serialize(doc), "email_id": email_id, "resource_type": "email"},
            actor_id=actor_id,
            actor_name=actor_name,
        )

        if auto_classify:
            return await self.classify_email(email_id, actor_id, actor_name)
        refreshed = await self.collection.find_one({"_id": result.inserted_id})
        return EmailModel.serialize(refreshed or doc)

    async def list_emails(
        self,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        urgency: Optional[str] = None,
        sentiment: Optional[str] = None,
        status_filter: Optional[str] = None,
        department: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if category:
            query["category"] = category
        if urgency:
            query["urgency"] = urgency
        if sentiment:
            query["sentiment"] = sentiment
        if status_filter:
            query["status"] = status_filter
        if department:
            query["assigned_department"] = department
        if search:
            query["$or"] = [
                {"subject": {"$regex": search, "$options": "i"}},
                {"sender": {"$regex": search, "$options": "i"}},
                {"body": {"$regex": search, "$options": "i"}},
            ]

        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort("created_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [EmailModel.serialize(doc) async for doc in cursor]
        return items, total

    async def get_email(self, email_id: str) -> Dict[str, Any]:
        oid = parse_object_id(email_id, "email_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found.",
            )
        return EmailModel.serialize(doc)

    async def classify_email(
        self, email_id: str, actor_id: str, actor_name: str
    ) -> Dict[str, Any]:
        oid = parse_object_id(email_id, "email_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found.",
            )

        analysis = await self.ai.classify_email(
            subject=doc["subject"],
            sender=doc["sender"],
            body=doc["body"],
        )

        assigned_dept = doc.get("assigned_department")
        if not assigned_dept or assigned_dept == "Unassigned":
            assigned_dept = analysis["recommended_department"]

        updates = {
            "category": analysis["category"],
            "urgency": analysis["urgency"],
            "sentiment": analysis["sentiment"],
            "summary": analysis["summary"],
            "assigned_department": assigned_dept,
            "status": EmailStatus.CLASSIFIED.value,
            "ai_provider": analysis["ai_provider"],
            "updated_at": datetime.now(timezone.utc),
        }

        updated_doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        serialized = EmailModel.serialize(updated_doc)

        severity = "warning" if serialized["urgency"] in {"High", "Critical"} else "info"
        await self.activity.record(
            action="email_classified",
            resource_type="email",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=(
                f"Classified email '{serialized['subject']}' as {serialized['category']} "
                f"({serialized['urgency']} urgency, routed to {serialized['assigned_department']})."
            ),
            severity=severity,
        )

        from app.services.workflow_engine import WorkflowEngine

        engine = WorkflowEngine(self.db)
        await engine.evaluate_event(
            trigger_event="email_classified",
            context={**serialized, "email_id": serialized["id"], "resource_type": "email"},
            actor_id=actor_id,
            actor_name=actor_name,
        )
        refreshed = await self.collection.find_one({"_id": oid})
        return EmailModel.serialize(refreshed or updated_doc)

    async def generate_reply(
        self, email_id: str, actor_id: str, actor_name: str
    ) -> Dict[str, Any]:
        oid = parse_object_id(email_id, "email_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found.",
            )

        if not doc.get("category"):
            classified = await self.classify_email(email_id, actor_id, actor_name)
        else:
            classified = EmailModel.serialize(doc)

        reply_result = await self.ai.generate_email_reply(
            subject=classified["subject"],
            sender=classified["sender"],
            body=classified["body"],
            category=classified["category"] or "General Enquiry",
            urgency=classified["urgency"],
            sentiment=classified["sentiment"] or "Neutral",
        )

        # Replies are saved as unapproved drafts and never sent automatically.
        updated_doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {
                "$set": {
                    "reply_draft": reply_result["reply_draft"],
                    "reply_approved": False,
                    "ai_provider": reply_result["ai_provider"],
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            return_document=True,
        )
        serialized = EmailModel.serialize(updated_doc)

        await self.activity.record(
            action="email_reply_drafted",
            resource_type="email",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Generated AI reply draft for '{serialized['subject']}' (awaiting approval).",
        )
        return serialized

    async def update_reply_draft(
        self,
        email_id: str,
        payload: EmailReplyDraftUpdate,
        actor_id: str,
        actor_name: str,
    ) -> Dict[str, Any]:
        oid = parse_object_id(email_id, "email_id")
        updates: Dict[str, Any] = {
            "reply_draft": payload.reply_draft.strip(),
            "reply_approved": payload.reply_approved,
            "updated_at": datetime.now(timezone.utc),
        }
        if payload.reply_approved:
            updates["status"] = EmailStatus.RESOLVED.value

        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found.",
            )
        serialized = EmailModel.serialize(doc)
        if payload.reply_approved:
            await self.activity.record(
                action="email_reply_approved",
                resource_type="email",
                resource_id=serialized["id"],
                actor_id=actor_id,
                actor_name=actor_name,
                message=f"Approved reply draft for '{serialized['subject']}'.",
            )
        return serialized

    async def assign_email(
        self,
        email_id: str,
        payload: EmailAssignRequest,
        actor_id: str,
        actor_name: str,
    ) -> Dict[str, Any]:
        oid = parse_object_id(email_id, "email_id")
        updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if payload.assigned_department is not None:
            updates["assigned_department"] = payload.assigned_department.strip()
        if payload.assigned_to is not None:
            updates["assigned_to"] = payload.assigned_to.strip() or None
        if payload.urgency is not None:
            updates["urgency"] = payload.urgency.value
        if payload.status is not None:
            updates["status"] = payload.status.value

        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found.",
            )
        serialized = EmailModel.serialize(doc)
        await self.activity.record(
            action="email_assigned",
            resource_type="email",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Updated routing for '{serialized['subject']}' -> {serialized['assigned_department']}.",
        )
        return serialized
