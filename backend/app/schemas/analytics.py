from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class OverviewMetrics(BaseModel):
    total_emails: int
    total_documents: int
    total_workflows: int
    active_workflows: int
    total_workflow_runs: int
    workflow_success_rate: float
    workflow_failure_rate: float
    pending_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    failed_tasks: int
    high_priority_emails: int


class ActivityTrendPoint(BaseModel):
    date: str
    emails: int
    documents: int
    workflows: int
    tasks: int


class CategoryBreakdown(BaseModel):
    name: str
    count: int


class AnalyticsActivityResponse(BaseModel):
    daily_trend: List[ActivityTrendPoint]
    email_categories: List[CategoryBreakdown]
    task_statuses: List[CategoryBreakdown]
    workflow_outcomes: List[CategoryBreakdown]


class AIReportResponse(BaseModel):
    generated_at: datetime
    ai_provider: str
    executive_summary: str
    highlights: List[str]
    recommendations: List[str]
    metrics_snapshot: Dict[str, Any]


class ActivityLogResponse(BaseModel):
    id: str
    actor_id: Optional[str] = None
    actor_name: str
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    message: str
    severity: str
    is_read: bool
    created_at: datetime
