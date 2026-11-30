from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.email import (
    EmailAssignRequest,
    EmailCreate,
    EmailReplyDraftUpdate,
    EmailResponse,
)
from app.services.email_service import EmailService

router = APIRouter(prefix="/emails", tags=["AI Email Intelligence"])


@router.post("", response_model=EmailResponse, status_code=status.HTTP_201_CREATED)
async def create_email(
    payload: EmailCreate,
    auto_classify: bool = Query(default=True),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.create_email(
        payload=payload,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
        auto_classify=auto_classify,
    )


@router.get("", response_model=PaginatedResponse[EmailResponse])
async def list_emails(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    category: Optional[str] = Query(default=None),
    urgency: Optional[str] = Query(default=None),
    sentiment: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    department: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    items, total = await service.list_emails(
        page=page,
        page_size=page_size,
        category=category,
        urgency=urgency,
        sentiment=sentiment,
        status_filter=status_filter,
        department=department,
        search=search,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: str,
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.get_email(email_id)


@router.post("/{email_id}/classify", response_model=EmailResponse)
async def classify_email(
    email_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.classify_email(
        email_id=email_id,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.post("/{email_id}/generate-reply", response_model=EmailResponse)
async def generate_email_reply(
    email_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.generate_reply(
        email_id=email_id,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.patch("/{email_id}/reply", response_model=EmailResponse)
async def update_email_reply_draft(
    email_id: str,
    payload: EmailReplyDraftUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.update_reply_draft(
        email_id=email_id,
        payload=payload,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )


@router.patch("/{email_id}/assign", response_model=EmailResponse)
async def assign_email(
    email_id: str,
    payload: EmailAssignRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = EmailService(db)
    return await service.assign_email(
        email_id=email_id,
        payload=payload,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )
