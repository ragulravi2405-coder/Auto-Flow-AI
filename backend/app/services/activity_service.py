from typing import Any, Dict, List, Optional, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.activity import ActivityLogModel
from app.utils.validators import parse_object_id


class ActivityService:
    """Service for recording and querying audit activity logs and notifications."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.collection = db[ActivityLogModel.collection_name]

    async def record(
        self,
        action: str,
        resource_type: str,
        message: str,
        actor_id: Optional[str] = None,
        actor_name: str = "System",
        resource_id: Optional[str] = None,
        severity: str = "info",
    ) -> Dict[str, Any]:
        doc = ActivityLogModel.build_document(
            actor_id=actor_id,
            actor_name=actor_name,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            message=message,
            severity=severity,
        )
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return ActivityLogModel.serialize(doc)

    async def list_logs(
        self,
        page: int = 1,
        page_size: int = 20,
        resource_type: Optional[str] = None,
        severity: Optional[str] = None,
        unread_only: bool = False,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if resource_type:
            query["resource_type"] = resource_type
        if severity:
            query["severity"] = severity
        if unread_only:
            query["is_read"] = False

        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort("created_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [ActivityLogModel.serialize(doc) async for doc in cursor]
        return items, total

    async def mark_read(self, log_id: str) -> Dict[str, Any]:
        oid = parse_object_id(log_id, "log_id")
        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": {"is_read": True}},
            return_document=True,
        )
        if not doc:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Activity log not found.",
            )
        return ActivityLogModel.serialize(doc)

    async def mark_all_read(self) -> int:
        res = await self.collection.update_many(
            {"is_read": False},
            {"$set": {"is_read": True}},
        )
        return res.modified_count
