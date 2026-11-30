from celery.schedules import crontab

from app.automation.background_tasks import celery_app

# Recurring Celery Beat automation schedule
celery_app.conf.beat_schedule = {
    "daily-business-analytics-summary": {
        "task": "autoflow.generate_daily_report",
        "schedule": crontab(hour=8, minute=0),
    },
    "daily-scheduled-workflow-check": {
        "task": "autoflow.evaluate_workflow_event",
        "schedule": crontab(hour=9, minute=0),
        "args": ("scheduled_daily", {"source": "celery_beat"}, "scheduler", "Daily Scheduler"),
    },
}
