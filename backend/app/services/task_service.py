from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.task import TaskModel, TaskPriority, TaskStatus
from app.models.user import UserModel
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.activity_service import ActivityService
from app.utils.validators import parse_object_id


class TaskService:
    """Manages business tasks, assignments, status transitions, and history."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.collection = db[TaskModel.collection_name]
        self.users = db[UserModel.collection_name]
        self.activity = ActivityService(db)

    async def _resolve_assignee_name(self, assigned_to: Optional[str]) -> Optional[str]:
        if not assigned_to:
            return None
        if assigned_to and len(assigned_to) == 24:
            try:
                oid = parse_object_id(assigned_to, "assigned_to")
                user = await self.users.find_one({"_id": oid})
                if user:
                    return user.get("name")
            except HTTPException:
                pass
        return assigned_to

    async def create_task(
        self,
        payload: TaskCreate,
        actor_id: str,
        actor_name: str,
        source_type: str = "manual",
        source_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        assignee_name = await self._resolve_assignee_name(payload.assigned_to)
        doc = TaskModel.build_document(
            title=payload.title,
            description=payload.description,
            priority=payload.priority.value,
            status=payload.status.value,
            assigned_to=payload.assigned_to,
            assigned_to_name=assignee_name,
            department=payload.department,
            due_date=payload.due_date,
            created_by=actor_id,
            source_type=source_type,
            source_id=source_id,
        )
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        serialized = TaskModel.serialize(doc)

        severity = "warning" if payload.priority == TaskPriority.CRITICAL else "info"
        await self.activity.record(
            action="task_created",
            resource_type="task",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Task '{serialized['title']}' created ({serialized['priority']} priority).",
            severity=severity,
        )

        if source_type != "workflow":
            from app.services.workflow_engine import WorkflowEngine

            engine = WorkflowEngine(self.db)
            await engine.evaluate_event(
                trigger_event="task_created",
                context={**serialized, "task_id": serialized["id"], "resource_type": "task"},
                actor_id=actor_id,
                actor_name=actor_name,
            )
            if payload.priority == TaskPriority.CRITICAL:
                await engine.evaluate_event(
                    trigger_event="task_critical",
                    context={**serialized, "task_id": serialized["id"], "resource_type": "task"},
                    actor_id=actor_id,
                    actor_name=actor_name,
                )
        return serialized

    async def list_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        status_filter: Optional[str] = None,
        priority: Optional[str] = None,
        department: Optional[str] = None,
        assigned_to: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if status_filter:
            query["status"] = status_filter
        if priority:
            query["priority"] = priority
        if department:
            query["department"] = department
        if assigned_to:
            query["assigned_to"] = assigned_to
        if search:
            query["$or"] = [
                {"title": {"$regex": search, "$options": "i"}},
                {"description": {"$regex": search, "$options": "i"}},
            ]

        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort("created_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [TaskModel.serialize(doc) async for doc in cursor]
        return items, total

    async def get_task(self, task_id: str) -> Dict[str, Any]:
        oid = parse_object_id(task_id, "task_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found.",
            )
        return TaskModel.serialize(doc)

    async def update_task(
        self,
        task_id: str,
        payload: TaskUpdate,
        actor_id: str,
        actor_name: str,
    ) -> Dict[str, Any]:
        oid = parse_object_id(task_id, "task_id")
        existing = await self.collection.find_one({"_id": oid})
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found.",
            )

        updates: Dict[str, Any] = {}
        changes: List[str] = []

        if payload.title is not None:
            updates["title"] = payload.title.strip()
            changes.append("title updated")
        if payload.description is not None:
            updates["description"] = payload.description.strip()
        if payload.priority is not None and payload.priority.value != existing.get("priority"):
            updates["priority"] = payload.priority.value
            changes.append(f"priority changed to {payload.priority.value}")
        if payload.status is not None and payload.status.value != existing.get("status"):
            updates["status"] = payload.status.value
            changes.append(f"status changed to {payload.status.value}")
        if payload.department is not None:
            updates["department"] = payload.department.strip()
            changes.append(f"department set to {updates['department']}")
        if payload.due_date is not None:
            updates["due_date"] = payload.due_date
            changes.append("due date updated")
        if payload.assigned_to is not None:
            updates["assigned_to"] = payload.assigned_to
            updates["assigned_to_name"] = await self._resolve_assignee_name(payload.assigned_to)
            changes.append(f"assigned to {updates['assigned_to_name'] or payload.assigned_to}")

        now = datetime.now(timezone.utc)
        updates["updated_at"] = now

        history_entry = {
            "event": "updated",
            "detail": ", ".join(changes) if changes else "Task details updated.",
            "actor": actor_name,
            "timestamp": now,
        }

        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates, "$push": {"history": history_entry}},
            return_document=True,
        )
        serialized = TaskModel.serialize(doc)
        await self.activity.record(
            action="task_updated",
            resource_type="task",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Task '{serialized['title']}': {history_entry['detail']}.",
        )
        return serialized

    async def delete_task(
        self, task_id: str, actor_id: str, actor_name: str
    ) -> None:
        oid = parse_object_id(task_id, "task_id")
        doc = await self.collection.find_one_and_delete({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found.",
            )
        await self.activity.record(
            action="task_deleted",
            resource_type="task",
            resource_id=task_id,
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Deleted task '{doc['title']}'.",
        )
