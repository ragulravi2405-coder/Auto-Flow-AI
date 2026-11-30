import asyncio
from typing import Any, Dict

from celery import Celery
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger("autoflow.celery")
settings = get_settings()

celery_app = Celery(
    "autoflow_ai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
    task_eager_propagates=True,
)


def _run_async(coro):
    return asyncio.run(coro)


async def _evaluate_workflow_async(
    trigger_event: str, context: Dict[str, Any], actor_id: str, actor_name: str
) -> Dict[str, Any]:
    from app.services.workflow_engine import WorkflowEngine

    client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    try:
        db = client[settings.MONGODB_DB_NAME]
        engine = WorkflowEngine(db)
        logs = await engine.evaluate_event(
            trigger_event=trigger_event,
            context=context,
            actor_id=actor_id,
            actor_name=actor_name,
        )
        return {"triggered": len(logs), "logs": logs}
    finally:
        client.close()


async def _daily_report_async() -> Dict[str, Any]:
    from app.services.analytics_service import AnalyticsService

    client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    try:
        db = client[settings.MONGODB_DB_NAME]
        analytics = AnalyticsService(db)
        return await analytics.generate_ai_report(
            actor_id="scheduler",
            actor_name="Celery Beat Scheduler",
        )
    finally:
        client.close()


@celery_app.task(name="autoflow.evaluate_workflow_event")
def evaluate_workflow_event_task(
    trigger_event: str,
    context: Dict[str, Any],
    actor_id: str = "system",
    actor_name: str = "Celery Worker",
) -> Dict[str, Any]:
    logger.info("Celery executing workflow evaluation for trigger '%s'.", trigger_event)
    return _run_async(_evaluate_workflow_async(trigger_event, context, actor_id, actor_name))


@celery_app.task(name="autoflow.generate_daily_report")
def generate_daily_report_task() -> Dict[str, Any]:
    logger.info("Celery Beat generating scheduled daily analytics report.")
    return _run_async(_daily_report_async())
