from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.database import get_db
from app.schemas.analytics import ActivityLogResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.activity_service import ActivityService

router = APIRouter(prefix="/activity", tags=["Activity & Notifications"])


@router.get("", response_model=PaginatedResponse[ActivityLogResponse])
async def list_activity_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    resource_type: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    unread_only: bool = Query(default=False),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = ActivityService(db)
    items, total = await service.list_logs(
        page=page,
        page_size=page_size,
        resource_type=resource_type,
        severity=severity,
        unread_only=unread_only,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.patch("/{log_id}/read", response_model=ActivityLogResponse)
async def mark_notification_read(
    log_id: str,
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = ActivityService(db)
    return await service.mark_read(log_id)


@router.post("/read-all", response_model=MessageResponse)
async def mark_all_notifications_read(
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = ActivityService(db)
    modified = await service.mark_all_read()
    return {"message": f"Marked {modified} notification(s) as read."}
