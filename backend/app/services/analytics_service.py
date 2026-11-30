from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.document import DocumentModel
from app.models.email import EmailCategory, EmailModel, UrgencyLevel
from app.models.task import TaskModel, TaskStatus
from app.models.workflow import WorkflowLogModel, WorkflowModel
from app.services.activity_service import ActivityService
from app.services.ai_service import AIService


class AnalyticsService:
    """Computes live business analytics from MongoDB collections and generates AI insights."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.emails = db[EmailModel.collection_name]
        self.documents = db[DocumentModel.collection_name]
        self.workflows = db[WorkflowModel.collection_name]
        self.workflow_logs = db[WorkflowLogModel.collection_name]
        self.tasks = db[TaskModel.collection_name]
        self.ai = AIService()
        self.activity = ActivityService(db)

    async def get_overview(self) -> Dict[str, Any]:
        total_emails = await self.emails.count_documents({})
        total_documents = await self.documents.count_documents({})
        total_workflows = await self.workflows.count_documents({})
        active_workflows = await self.workflows.count_documents({"is_active": True})

        total_runs = await self.workflow_logs.count_documents({})
        success_runs = await self.workflow_logs.count_documents({"status": "success"})
        failed_runs = await self.workflow_logs.count_documents({"status": "failed"})

        if total_runs > 0:
            success_rate = round((success_runs / total_runs) * 100, 1)
            failure_rate = round((failed_runs / total_runs) * 100, 1)
        else:
            success_rate = 100.0
            failure_rate = 0.0

        pending_tasks = await self.tasks.count_documents({"status": TaskStatus.PENDING.value})
        in_progress_tasks = await self.tasks.count_documents({"status": TaskStatus.IN_PROGRESS.value})
        completed_tasks = await self.tasks.count_documents({"status": TaskStatus.COMPLETED.value})
        failed_tasks = await self.tasks.count_documents({"status": TaskStatus.FAILED.value})

        high_priority_emails = await self.emails.count_documents(
            {"urgency": {"$in": [UrgencyLevel.HIGH.value, UrgencyLevel.CRITICAL.value]}}
        )

        return {
            "total_emails": total_emails,
            "total_documents": total_documents,
            "total_workflows": total_workflows,
            "active_workflows": active_workflows,
            "total_workflow_runs": total_runs,
            "workflow_success_rate": success_rate,
            "workflow_failure_rate": failure_rate,
            "pending_tasks": pending_tasks,
            "in_progress_tasks": in_progress_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "high_priority_emails": high_priority_emails,
        }

    async def get_activity_breakdown(self, days: int = 7) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        start_day = (now - timedelta(days=days - 1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        day_buckets: Dict[str, Dict[str, int]] = {}
        for i in range(days):
            d = (start_day + timedelta(days=i)).strftime("%Y-%m-%d")
            day_buckets[d] = {"emails": 0, "documents": 0, "workflows": 0, "tasks": 0}

        async def _tally(collection, date_field: str, bucket_key: str) -> None:
            cursor = collection.find({date_field: {"$gte": start_day}})
            async for doc in cursor:
                dt = doc.get(date_field)
                if isinstance(dt, datetime):
                    key = dt.strftime("%Y-%m-%d")
                    if key in day_buckets:
                        day_buckets[key][bucket_key] += 1

        await _tally(self.emails, "created_at", "emails")
        await _tally(self.documents, "created_at", "documents")
        await _tally(self.workflow_logs, "executed_at", "workflows")
        await _tally(self.tasks, "created_at", "tasks")

        daily_trend = [
            {"date": day, **counts} for day, counts in day_buckets.items()
        ]

        email_categories: List[Dict[str, Any]] = []
        for cat in EmailCategory:
            count = await self.emails.count_documents({"category": cat.value})
            email_categories.append({"name": cat.value, "count": count})

        task_statuses: List[Dict[str, Any]] = []
        for st in TaskStatus:
            count = await self.tasks.count_documents({"status": st.value})
            task_statuses.append({"name": st.value, "count": count})

        workflow_outcomes = [
            {"name": "Success", "count": await self.workflow_logs.count_documents({"status": "success"})},
            {"name": "Failed", "count": await self.workflow_logs.count_documents({"status": "failed"})},
            {"name": "Skipped", "count": await self.workflow_logs.count_documents({"status": "skipped"})},
        ]

        return {
            "daily_trend": daily_trend,
            "email_categories": email_categories,
            "task_statuses": task_statuses,
            "workflow_outcomes": workflow_outcomes,
        }

    async def generate_ai_report(
        self, actor_id: str = "system", actor_name: str = "System"
    ) -> Dict[str, Any]:
        metrics = await self.get_overview()
        report = await self.ai.generate_daily_summary(metrics)

        await self.activity.record(
            action="ai_report_generated",
            resource_type="analytics",
            actor_id=actor_id,
            actor_name=actor_name,
            message="Generated AI executive summary from live operational metrics.",
        )

        return {
            "generated_at": datetime.now(timezone.utc),
            "ai_provider": report["ai_provider"],
            "executive_summary": report["executive_summary"],
            "highlights": report["highlights"],
            "recommendations": report["recommendations"],
            "metrics_snapshot": metrics,
        }
