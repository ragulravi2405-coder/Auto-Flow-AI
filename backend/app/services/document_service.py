import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import pdfplumber
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import get_settings
from app.models.document import DocumentModel, DocumentStatus
from app.services.activity_service import ActivityService
from app.services.ai_service import AIService
from app.utils.logger import get_logger
from app.utils.validators import parse_object_id, validate_pdf_upload

logger = get_logger("autoflow.documents")


class DocumentService:
    """Service handling safe PDF upload, text extraction, and AI field parsing."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.collection = db[DocumentModel.collection_name]
        self.settings = get_settings()
        self.ai = AIService()
        self.activity = ActivityService(db)

    def _ensure_upload_dir(self) -> Path:
        upload_dir = Path(self.settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        return upload_dir

    @staticmethod
    def extract_pdf_text(file_bytes: bytes) -> Tuple[str, int]:
        """Extract text from PDF bytes using PyMuPDF, falling back to pdfplumber."""
        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as pdf_doc:
                pages = [page.get_text("text") or "" for page in pdf_doc]
                combined = "\n".join(pages).strip()
                if combined:
                    return combined, len(pdf_doc)
        except Exception as exc:
            logger.warning("PyMuPDF extraction failed, trying pdfplumber: %s", exc)

        try:
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf_doc:
                pages = [page.extract_text() or "" for page in pdf_doc.pages]
                combined = "\n".join(pages).strip()
                return combined, len(pdf_doc.pages)
        except Exception as exc:
            logger.error("pdfplumber extraction failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Could not extract text from the uploaded PDF.",
            )

    async def upload_document(
        self,
        file: UploadFile,
        actor_id: str,
        actor_name: str,
        auto_process: bool = True,
    ) -> Dict[str, Any]:
        content_bytes = await file.read()
        safe_name, size = validate_pdf_upload(
            filename=file.filename or "document.pdf",
            content_type=file.content_type or "",
            content_bytes=content_bytes,
            max_bytes=self.settings.max_upload_bytes,
        )

        upload_dir = self._ensure_upload_dir()
        unique_filename = f"{uuid.uuid4().hex}_{safe_name}"
        stored_path = upload_dir / unique_filename
        stored_path.write_bytes(content_bytes)

        doc = DocumentModel.build_document(
            filename=safe_name,
            stored_path=str(stored_path),
            content_type=file.content_type or "application/pdf",
            file_size=size,
            uploaded_by=actor_id,
        )
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        doc_id = str(result.inserted_id)

        await self.activity.record(
            action="document_uploaded",
            resource_type="document",
            resource_id=doc_id,
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Uploaded PDF '{safe_name}' ({size} bytes).",
        )

        if auto_process:
            return await self.process_document(doc_id, actor_id, actor_name, file_bytes=content_bytes)
        return DocumentModel.serialize(doc)

    async def process_document(
        self,
        document_id: str,
        actor_id: str,
        actor_name: str,
        file_bytes: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        oid = parse_object_id(document_id, "document_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if file_bytes is None:
            stored_path = Path(doc.get("stored_path", ""))
            if not stored_path.exists():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Stored document file is missing from disk.",
                )
            file_bytes = stored_path.read_bytes()

        try:
            raw_text, page_count = self.extract_pdf_text(file_bytes)
            analysis = await self.ai.analyze_document(doc["filename"], raw_text)
            updates = {
                "raw_text": raw_text,
                "page_count": page_count,
                "document_type": analysis["document_type"],
                "summary": analysis["summary"],
                "extracted_fields": analysis["extracted_fields"],
                "ai_provider": analysis["ai_provider"],
                "status": DocumentStatus.PROCESSED.value,
                "updated_at": datetime.now(timezone.utc),
            }
        except HTTPException:
            await self.collection.update_one(
                {"_id": oid},
                {"$set": {"status": DocumentStatus.FAILED.value, "updated_at": datetime.now(timezone.utc)}},
            )
            raise

        updated_doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        serialized = DocumentModel.serialize(updated_doc)

        await self.activity.record(
            action="document_processed",
            resource_type="document",
            resource_id=serialized["id"],
            actor_id=actor_id,
            actor_name=actor_name,
            message=f"Processed '{serialized['filename']}' as {serialized['document_type']}.",
        )

        from app.services.workflow_engine import WorkflowEngine

        engine = WorkflowEngine(self.db)
        await engine.evaluate_event(
            trigger_event="document_processed",
            context={
                **serialized,
                "document_id": serialized["id"],
                "resource_type": "document",
            },
            actor_id=actor_id,
            actor_name=actor_name,
        )
        return serialized

    async def list_documents(
        self,
        page: int = 1,
        page_size: int = 20,
        document_type: Optional[str] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query: Dict[str, Any] = {}
        if document_type:
            query["document_type"] = document_type
        if status_filter:
            query["status"] = status_filter
        if search:
            query["$or"] = [
                {"filename": {"$regex": search, "$options": "i"}},
                {"summary": {"$regex": search, "$options": "i"}},
                {"raw_text": {"$regex": search, "$options": "i"}},
            ]

        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort("created_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = [DocumentModel.serialize(doc) async for doc in cursor]
        return items, total

    async def get_document(self, document_id: str) -> Dict[str, Any]:
        oid = parse_object_id(document_id, "document_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        return DocumentModel.serialize(doc)
