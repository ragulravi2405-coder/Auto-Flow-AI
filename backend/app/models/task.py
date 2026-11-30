from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class TaskStatus(str, Enum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    FAILED = "Failed"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TaskModel:
    """MongoDB persistence helper for the tasks collection."""

    collection_name = "tasks"

    @staticmethod
    def build_document(
        title: str,
        description: str,
        priority: str,
        status: str,
        assigned_to: Optional[str],
        assigned_to_name: Optional[str],
        department: str,
        due_date: Optional[datetime],
        created_by: str,
        source_type: str = "manual",
        source_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "title": title.strip(),
            "description": description.strip(),
            "priority": priority,
            "status": status,
            "assigned_to": assigned_to,
            "assigned_to_name": assigned_to_name,
            "department": department.strip() or "Operations",
            "due_date": due_date,
            "source_type": source_type,
            "source_id": source_id,
            "history": [
                {
                    "event": "created",
                    "detail": f"Task created with status '{status}' and priority '{priority}'.",
                    "actor": created_by,
                    "timestamp": now,
                }
            ],
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "title": doc["title"],
            "description": doc.get("description", ""),
            "priority": doc.get("priority", TaskPriority.MEDIUM.value),
            "status": doc.get("status", TaskStatus.PENDING.value),
            "assigned_to": doc.get("assigned_to"),
            "assigned_to_name": doc.get("assigned_to_name"),
            "department": doc.get("department", "Operations"),
            "due_date": doc.get("due_date"),
            "source_type": doc.get("source_type", "manual"),
            "source_id": doc.get("source_id"),
            "history": doc.get("history", []),
            "created_by": doc.get("created_by"),
            "created_at": doc["created_at"],
            "updated_at": doc.get("updated_at", doc["created_at"]),
        }
