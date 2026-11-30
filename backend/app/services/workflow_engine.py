import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.automation.rules import RuleEvaluator
from app.models.email import EmailModel
from app.models.task import TaskModel, TaskPriority, TaskStatus
from app.models.workflow import WorkflowLogModel, WorkflowModel
from app.schemas.task import TaskCreate, TaskUpdate
from app.schemas.workflow import WorkflowCreate, WorkflowUpdate
from app.services.activity_service import ActivityService
from app.services.task_service import TaskService
from app.utils.logger import get_logger
from app.utils.validators import parse_object_id

logger = get_logger("autoflow.workflow_engine")


class WorkflowEngine:
    """Python-powered workflow automation engine with rule evaluation and execution logs."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.workflows = db[WorkflowModel.collection_name]
        self.logs = db[WorkflowLogModel.collection_name]
        self.emails = db[EmailModel.collection_name]
        self.tasks = db[TaskModel.collection_name]
        self.task_service = TaskService(db)
        self.activity = ActivityService(db)

    async def create_workflow(
        self, payload: WorkflowCreate, actor_id: str, actor_name: str
    ) -> Dict[str, Any]:
        doc = WorkflowModel.build_document(
            name=payload.name,
            description=payload.description,
            trigger_event=payload.trigger_event.value,
            conditions=[c.model_dump() for c in payload.conditions],
            actions=[a.model_dump() for a in payload.actions],
            is_active=payload.is_active,
            created_by=actor_id,
        )
        result = await self.workflows.insert_one(doc)
        doc["_id"] = result.inserted_id
        serialized = WorkflowModel.serialize(doc)

        await self.activity.record(
            action="workflow_created",
            resource_type="workflow",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Created workflow '{serialized['name']}' on trigger '{serialized['trigger_event']}'.",
        )
        return serialized

    async def list_workflows(
        self,
        page: int = 1,
        page_size: int = 20,
        trigger_event: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if trigger_event:
            query["trigger_event"] = trigger_event
        if is_active is not None:
            query["is_active"] = is_active

        total = await self.workflows.count_documents(query)
        cursor = (
            self.workflows.find(query)
            .sort("created_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [WorkflowModel.serialize(doc) async for doc in cursor]
        return items, total

    async def get_workflow(self, workflow_id: str) -> Dict[str, Any]:
        oid = parse_object_id(workflow_id, "workflow_id")
        doc = await self.workflows.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found.",
            )
        return WorkflowModel.serialize(doc)

    async def update_workflow(
        self,
        workflow_id: str,
        payload: WorkflowUpdate,
        actor_id: str,
        actor_name: str,
    ) -> Dict[str, Any]:
        oid = parse_object_id(workflow_id, "workflow_id")
        updates: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if payload.name is not None:
            updates["name"] = payload.name.strip()
        if payload.description is not None:
            updates["description"] = payload.description.strip()
        if payload.trigger_event is not None:
            updates["trigger_event"] = payload.trigger_event.value
        if payload.conditions is not None:
            updates["conditions"] = [c.model_dump() for c in payload.conditions]
        if payload.actions is not None:
            updates["actions"] = [a.model_dump() for a in payload.actions]
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active

        doc = await self.workflows.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found.",
            )
        serialized = WorkflowModel.serialize(doc)
        await self.activity.record(
            action="workflow_updated",
            resource_type="workflow",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Updated workflow '{serialized['name']}'.",
        )
        return serialized

    async def delete_workflow(
        self, workflow_id: str, actor_id: str, actor_name: str
    ) -> None:
        oid = parse_object_id(workflow_id, "workflow_id")
        doc = await self.workflows.find_one_and_delete({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found.",
            )
        await self.activity.record(
            action="workflow_deleted",
            resource_type="workflow",
            resource_id=workflow_id,
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Deleted workflow '{doc['name']}'.",
        )

    async def list_logs(
        self,
        page: int = 1,
        page_size: int = 20,
        workflow_id: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if workflow_id:
            query["workflow_id"] = workflow_id
        if status_filter:
            query["status"] = status_filter

        total = await self.logs.count_documents(query)
        cursor = (
            self.logs.find(query)
            .sort("executed_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [WorkflowLogModel.serialize(doc) async for doc in cursor]
        return items, total

    async def execute_workflow(
        self,
        workflow_id: str,
        context: Dict[str, Any],
        actor_id: str,
        actor_name: str,
        ignore_conditions: bool = False,
    ) -> Dict[str, Any]:
        oid = parse_object_id(workflow_id, "workflow_id")
        wf = await self.workflows.find_one({"_id": oid})
        if not wf:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found.",
            )
        return await self._run_single_workflow(
            wf=wf,
            context=context,
            actor_id=actor_id,
            actor_name=actor_name,
            ignore_conditions=ignore_conditions,
        )

    async def evaluate_event(
        self,
        trigger_event: str,
        context: Dict[str, Any],
        actor_id: str = "system",
        actor_name: str = "Workflow Engine",
    ) -> List[Dict[str, Any]]:
        """Evaluate all active workflows matching a trigger event."""
        cursor = self.workflows.find(
            {"trigger_event": trigger_event, "is_active": True}
        )
        results: List[Dict[str, Any]] = []
        async for wf in cursor:
            if RuleEvaluator.matches_all(wf.get("conditions", []), context):
                log_entry = await self._run_single_workflow(
                    wf=wf,
                    context=context,
                    actor_id=actor_id,
                    actor_name=actor_name,
                    ignore_conditions=True,
                )
                results.append(log_entry)
        return results

    async def _run_single_workflow(
        self,
        wf: Dict[str, Any],
        context: Dict[str, Any],
        actor_id: str,
        actor_name: str,
        ignore_conditions: bool = False,
    ) -> Dict[str, Any]:
        started = time.perf_counter()
        wf_id = str(wf["_id"])
        wf_name = wf["name"]
        trigger = wf["trigger_event"]

        if not ignore_conditions and not RuleEvaluator.matches_all(
            wf.get("conditions", []), context
        ):
            duration_ms = int((time.perf_counter() - started) * 1000)
            log_doc = WorkflowLogModel.build_document(
                workflow_id=wf_id,
                workflow_name=wf_name,
                trigger_event=trigger,
                status="skipped",
                actions_executed=[],
                context_summary=self._summarize_context(context),
                duration_ms=duration_ms,
            )
            res = await self.logs.insert_one(log_doc)
            log_doc["_id"] = res.inserted_id
            return WorkflowLogModel.serialize(log_doc)

        actions_executed: List[str] = []
        try:
            for action in wf.get("actions", []):
                summary = await self._execute_action(
                    action=action,
                    context=context,
                    workflow_name=wf_name,
                    actor_id=actor_id,
                    actor_name=actor_name,
                )
                actions_executed.append(summary)

            now = datetime.now(timezone.utc)
            await self.workflows.update_one(
                {"_id": wf["_id"]},
                {
                    "$inc": {"execution_count": 1},
                    "$set": {"last_executed_at": now, "updated_at": now},
                },
            )
            duration_ms = int((time.perf_counter() - started) * 1000)
            log_doc = WorkflowLogModel.build_document(
                workflow_id=wf_id,
                workflow_name=wf_name,
                trigger_event=trigger,
                status="success",
                actions_executed=actions_executed,
                context_summary=self._summarize_context(context),
                duration_ms=duration_ms,
            )
            res = await self.logs.insert_one(log_doc)
            log_doc["_id"] = res.inserted_id

            await self.activity.record(
                action="workflow_executed",
                resource_type="workflow",
                resource_id=wf_id,
                actor_id=actor_id,
                actor_name=actor_name,
                message=f"Workflow '{wf_name}' succeeded ({len(actions_executed)} action(s)).",
            )
            return WorkflowLogModel.serialize(log_doc)

        except Exception as exc:
            logger.exception("Workflow '%s' execution failed: %s", wf_name, exc)
            duration_ms = int((time.perf_counter() - started) * 1000)
            log_doc = WorkflowLogModel.build_document(
                workflow_id=wf_id,
                workflow_name=wf_name,
                trigger_event=trigger,
                status="failed",
                actions_executed=actions_executed,
                context_summary=self._summarize_context(context),
                error_message=str(exc),
                duration_ms=duration_ms,
            )
            res = await self.logs.insert_one(log_doc)
            log_doc["_id"] = res.inserted_id

            await self.activity.record(
                action="workflow_failed",
                resource_type="workflow",
                resource_id=wf_id,
                actor_id=actor_id,
                actor_name=actor_name,
                message=f"Workflow '{wf_name}' failed: {exc}",
                severity="error",
            )
            return WorkflowLogModel.serialize(log_doc)

    async def _execute_action(
        self,
        action: Dict[str, Any],
        context: Dict[str, Any],
        workflow_name: str,
        actor_id: str,
        actor_name: str,
    ) -> str:
        action_type = action.get("type", "").lower()
        params = action.get("params") or {}

        if action_type in {"set_priority", "mark_high_priority"}:
            priority = params.get("priority", TaskPriority.HIGH.value)
            email_id = context.get("email_id") or context.get("id")
            if email_id and context.get("resource_type", "email") == "email":
                try:
                    oid = parse_object_id(str(email_id), "email_id")
                    await self.emails.update_one(
                        {"_id": oid},
                        {"$set": {"urgency": priority, "updated_at": datetime.now(timezone.utc)}},
                    )
                except HTTPException:
                    pass
            return f"Set priority to {priority}"

        if action_type == "assign_department":
            department = params.get("department", "Customer Support")
            email_id = context.get("email_id") or context.get("id")
            if email_id and context.get("resource_type", "email") == "email":
                try:
                    oid = parse_object_id(str(email_id), "email_id")
                    await self.emails.update_one(
                        {"_id": oid},
                        {
                            "$set": {
                                "assigned_department": department,
                                "updated_at": datetime.now(timezone.utc),
                            }
                        },
                    )
                except HTTPException:
                    pass
            return f"Assigned to {department} department"

        if action_type == "create_task":
            subject_hint = context.get("subject") or context.get("filename") or workflow_name
            title = params.get("title") or f"[{workflow_name}] Follow up: {subject_hint}"
            description = params.get("description") or (
                f"Automated task created by workflow '{workflow_name}'. "
                f"Context summary: {context.get('summary', '')}"
            )
            priority_raw = params.get("priority", context.get("urgency", TaskPriority.HIGH.value))
            priority = (
                TaskPriority(priority_raw)
                if priority_raw in {p.value for p in TaskPriority}
                else TaskPriority.HIGH
            )
            department = params.get("department") or context.get("assigned_department") or "Operations"
            task_payload = TaskCreate(
                title=title[:200],
                description=description[:2000],
                priority=priority,
                status=TaskStatus.PENDING,
                assigned_to=params.get("assigned_to"),
                department=department,
            )
            created = await self.task_service.create_task(
                payload=task_payload,
                actor_id=actor_id,
                actor_name=actor_name,
                source_type="workflow",
                source_id=str(context.get("id") or ""),
            )
            return f"Created task '{created['title']}'"

        if action_type == "update_task_status":
            task_id = params.get("task_id") or context.get("task_id")
            new_status = params.get("status", TaskStatus.IN_PROGRESS.value)
            if not task_id:
                raise ValueError("update_task_status requires 'task_id' in params or context.")
            await self.task_service.update_task(
                task_id=str(task_id),
                payload=TaskUpdate(status=TaskStatus(new_status)),
                actor_id=actor_id,
                actor_name=actor_name,
            )
            return f"Updated task {task_id} status to {new_status}"

        if action_type == "notify":
            msg = params.get("message") or f"Workflow '{workflow_name}' triggered notification."
            severity = params.get("severity", "warning")
            await self.activity.record(
                action="workflow_notification",
                resource_type="workflow",
                resource_id=str(context.get("id") or ""),
                actor_id=actor_id,
                actor_name=actor_name,
                message=msg,
                severity=severity,
            )
            return f"Sent dashboard notification ({severity})"

        if action_type == "generate_daily_report":
            from app.services.analytics_service import AnalyticsService

            analytics = AnalyticsService(self.db)
            report = await analytics.generate_ai_report(actor_id=actor_id, actor_name=actor_name)
            return f"Generated daily report ({report['ai_provider']})"

        raise ValueError(f"Unsupported workflow action type '{action_type}'.")

    @staticmethod
    def _summarize_context(context: Dict[str, Any]) -> Dict[str, Any]:
        allowed_keys = {
            "id",
            "email_id",
            "document_id",
            "task_id",
            "subject",
            "filename",
            "category",
            "urgency",
            "sentiment",
            "document_type",
            "priority",
            "status",
            "assigned_department",
        }
        return {k: v for k, v in context.items() if k in allowed_keys}
