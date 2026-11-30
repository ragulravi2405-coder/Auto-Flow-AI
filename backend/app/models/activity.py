from datetime import datetime, timezone
from typing import Any, Dict, Optional


class ActivityLogModel:
    """MongoDB persistence helper for activity logs and dashboard notifications."""

    collection_name = "activity_logs"

    @staticmethod
    def build_document(
        actor_id: Optional[str],
        actor_name: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str],
        message: str,
        severity: str = "info",
    ) -> Dict[str, Any]:
        return {
            "actor_id": actor_id,
            "actor_name": actor_name,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "message": message,
            "severity": severity,
            "is_read": False,
            "created_at": datetime.now(timezone.utc),
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "actor_id": doc.get("actor_id"),
            "actor_name": doc.get("actor_name", "System"),
            "action": doc["action"],
            "resource_type": doc["resource_type"],
            "resource_id": doc.get("resource_id"),
            "message": doc["message"],
            "severity": doc.get("severity", "info"),
            "is_read": doc.get("is_read", False),
            "created_at": doc["created_at"],
        }
