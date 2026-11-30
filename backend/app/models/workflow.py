from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class TriggerEvent(str, Enum):
    EMAIL_RECEIVED = "email_received"
    EMAIL_CLASSIFIED = "email_classified"
    DOCUMENT_PROCESSED = "document_processed"
    TASK_CREATED = "task_created"
    TASK_CRITICAL = "task_critical"
    SCHEDULED_DAILY = "scheduled_daily"
    MANUAL = "manual"


class ConditionOperator(str, Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    IN = "in"


class WorkflowModel:
    """MongoDB persistence helper for the workflows collection."""

    collection_name = "workflows"

    @staticmethod
    def build_document(
        name: str,
        description: str,
        trigger_event: str,
        conditions: List[Dict[str, Any]],
        actions: List[Dict[str, Any]],
        is_active: bool,
        created_by: str,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "name": name.strip(),
            "description": description.strip(),
            "trigger_event": trigger_event,
            "conditions": conditions,
            "actions": actions,
            "is_active": is_active,
            "execution_count": 0,
            "last_executed_at": None,
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "name": doc["name"],
            "description": doc.get("description", ""),
            "trigger_event": doc["trigger_event"],
            "conditions": doc.get("conditions", []),
            "actions": doc.get("actions", []),
            "is_active": doc.get("is_active", True),
            "execution_count": doc.get("execution_count", 0),
            "last_executed_at": doc.get("last_executed_at"),
            "created_by": doc.get("created_by"),
            "created_at": doc["created_at"],
            "updated_at": doc.get("updated_at", doc["created_at"]),
        }


class WorkflowLogModel:
    """MongoDB persistence helper for the workflow_logs collection."""

    collection_name = "workflow_logs"

    @staticmethod
    def build_document(
        workflow_id: str,
        workflow_name: str,
        trigger_event: str,
        status: str,
        actions_executed: List[str],
        context_summary: Dict[str, Any],
        error_message: Optional[str] = None,
        duration_ms: int = 0,
    ) -> Dict[str, Any]:
        return {
            "workflow_id": workflow_id,
            "workflow_name": workflow_name,
            "trigger_event": trigger_event,
            "status": status,
            "actions_executed": actions_executed,
            "context_summary": context_summary,
            "error_message": error_message,
            "duration_ms": duration_ms,
            "executed_at": datetime.now(timezone.utc),
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "workflow_id": doc["workflow_id"],
            "workflow_name": doc["workflow_name"],
            "trigger_event": doc["trigger_event"],
            "status": doc["status"],
            "actions_executed": doc.get("actions_executed", []),
            "context_summary": doc.get("context_summary", {}),
            "error_message": doc.get("error_message"),
            "duration_ms": doc.get("duration_ms", 0),
            "executed_at": doc["executed_at"],
        }
