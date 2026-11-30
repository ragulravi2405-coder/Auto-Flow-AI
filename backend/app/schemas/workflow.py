from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.workflow import ConditionOperator, TriggerEvent


class WorkflowCondition(BaseModel):
    field: str = Field(..., min_length=1, max_length=80)
    operator: ConditionOperator = ConditionOperator.EQUALS
    value: Any


class WorkflowAction(BaseModel):
    type: str = Field(..., min_length=1, max_length=60)
    params: Dict[str, Any] = Field(default_factory=dict)


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)
    trigger_event: TriggerEvent
    conditions: List[WorkflowCondition] = Field(default_factory=list)
    actions: List[WorkflowAction] = Field(..., min_length=1)
    is_active: bool = True


class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    trigger_event: Optional[TriggerEvent] = None
    conditions: Optional[List[WorkflowCondition]] = None
    actions: Optional[List[WorkflowAction]] = None
    is_active: Optional[bool] = None


class WorkflowExecuteRequest(BaseModel):
    context: Dict[str, Any] = Field(default_factory=dict)


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    trigger_event: TriggerEvent
    conditions: List[WorkflowCondition]
    actions: List[WorkflowAction]
    is_active: bool
    execution_count: int
    last_executed_at: Optional[datetime] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class WorkflowLogResponse(BaseModel):
    id: str
    workflow_id: str
    workflow_name: str
    trigger_event: str
    status: str
    actions_executed: List[str]
    context_summary: Dict[str, Any]
    error_message: Optional[str] = None
    duration_ms: int
    executed_at: datetime
