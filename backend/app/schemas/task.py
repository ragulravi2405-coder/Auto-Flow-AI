from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.task import TaskPriority, TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    department: str = Field(default="Operations", min_length=2, max_length=80)
    due_date: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    assigned_to: Optional[str] = None
    department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    due_date: Optional[datetime] = None


class TaskResponse(BaseModel):
    id: str
    title: str
    description: str
    priority: TaskPriority
    status: TaskStatus
    assigned_to: Optional[str] = None
    assigned_to_name: Optional[str] = None
    department: str
    due_date: Optional[datetime] = None
    source_type: str = "manual"
    source_id: Optional[str] = None
    history: List[Dict[str, Any]] = []
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
