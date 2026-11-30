from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class EmailCategory(str, Enum):
    CUSTOMER_SUPPORT = "Customer Support"
    COMPLAINT = "Complaint"
    PAYMENT = "Payment"
    SALES = "Sales"
    GENERAL_ENQUIRY = "General Enquiry"
    TECHNICAL_ISSUE = "Technical Issue"


class UrgencyLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class SentimentType(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class EmailStatus(str, Enum):
    NEW = "New"
    CLASSIFIED = "Classified"
    IN_REVIEW = "In Review"
    RESOLVED = "Resolved"


class EmailModel:
    """MongoDB persistence helper for the emails collection."""

    collection_name = "emails"

    @staticmethod
    def build_document(
        subject: str,
        sender: str,
        body: str,
        created_by: str,
        department: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "subject": subject.strip(),
            "sender": sender.strip(),
            "body": body.strip(),
            "category": None,
            "urgency": UrgencyLevel.MEDIUM.value,
            "sentiment": None,
            "summary": None,
            "reply_draft": None,
            "reply_approved": False,
            "assigned_department": department or "Unassigned",
            "assigned_to": None,
            "status": EmailStatus.NEW.value,
            "ai_provider": None,
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "subject": doc["subject"],
            "sender": doc["sender"],
            "body": doc["body"],
            "category": doc.get("category"),
            "urgency": doc.get("urgency", UrgencyLevel.MEDIUM.value),
            "sentiment": doc.get("sentiment"),
            "summary": doc.get("summary"),
            "reply_draft": doc.get("reply_draft"),
            "reply_approved": doc.get("reply_approved", False),
            "assigned_department": doc.get("assigned_department", "Unassigned"),
            "assigned_to": doc.get("assigned_to"),
            "status": doc.get("status", EmailStatus.NEW.value),
            "ai_provider": doc.get("ai_provider"),
            "created_by": doc.get("created_by"),
            "created_at": doc["created_at"],
            "updated_at": doc.get("updated_at", doc["created_at"]),
        }
