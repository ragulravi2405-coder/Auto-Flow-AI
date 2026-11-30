from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.database import get_db
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.workflow import (
    WorkflowCreate,
    WorkflowExecuteRequest,
    WorkflowLogResponse,
    WorkflowResponse,
    WorkflowUpdate,
)
from app.services.workflow_engine import WorkflowEngine

router = APIRouter(prefix="/workflows", tags=["Workflow Automation"])


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    return await engine.create_workflow(
        payload=payload,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.get("", response_model=PaginatedResponse[WorkflowResponse])
async def list_workflows(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    trigger_event: Optional[str] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    items, total = await engine.list_workflows(
        page=page,
        page_size=page_size,
        trigger_event=trigger_event,
        is_active=is_active,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/logs", response_model=PaginatedResponse[WorkflowLogResponse])
async def list_workflow_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    workflow_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    items, total = await engine.list_logs(
        page=page,
        page_size=page_size,
        workflow_id=workflow_id,
        status_filter=status_filter,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    return await engine.get_workflow(workflow_id)


@router.post("/{workflow_id}/execute", response_model=WorkflowLogResponse)
async def execute_workflow(
    workflow_id: str,
    payload: Optional[WorkflowExecuteRequest] = None,
    ignore_conditions: bool = Query(default=False),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    context = payload.context if payload else {}
    return await engine.execute_workflow(
        workflow_id=workflow_id,
        context=context,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
        ignore_conditions=ignore_conditions,
    )


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    return await engine.update_workflow(
        workflow_id=workflow_id,
        payload=payload,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.delete("/{workflow_id}", response_model=MessageResponse)
async def delete_workflow(
    workflow_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    engine = WorkflowEngine(db)
    await engine.delete_workflow(
        workflow_id=workflow_id,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )
    return {"message": "Workflow deleted successfully."}
