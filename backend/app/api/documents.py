from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.document import DocumentResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Smart Document Processing"])


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    auto_process: bool = Query(default=True),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = DocumentService(db)
    return await service.upload_document(
        file=file,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
        auto_process=auto_process,
    )


@router.get("", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    document_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = DocumentService(db)
    items, total = await service.list_documents(
        page=page,
        page_size=page_size,
        document_type=document_type,
        status_filter=status_filter,
        search=search,
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    _current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = DocumentService(db)
    return await service.get_document(document_id)


@router.post("/{document_id}/process", response_model=DocumentResponse)
async def process_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    service = DocumentService(db)
    return await service.process_document(
        document_id=document_id,
        actor_id=current_user["id"],
        actor_name=current_user["name"],
    )
