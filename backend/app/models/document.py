from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict


class DocumentType(str, Enum):
    INVOICE = "Invoice"
    CONTRACT = "Contract"
    REPORT = "Report"
    RECEIPT = "Receipt"
    PROPOSAL = "Proposal"
    OTHER = "Other"


class DocumentStatus(str, Enum):
    UPLOADED = "Uploaded"
    PROCESSED = "Processed"
    FAILED = "Failed"


class DocumentModel:
    """MongoDB persistence helper for the documents collection."""

    collection_name = "documents"

    @staticmethod
    def build_document(
        filename: str,
        stored_path: str,
        content_type: str,
        file_size: int,
        uploaded_by: str,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "filename": filename,
            "stored_path": stored_path,
            "content_type": content_type,
            "file_size": file_size,
            "raw_text": "",
            "page_count": 0,
            "document_type": DocumentType.OTHER.value,
            "summary": None,
            "extracted_fields": {},
            "status": DocumentStatus.UPLOADED.value,
            "ai_provider": None,
            "uploaded_by": uploaded_by,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "filename": doc["filename"],
            "content_type": doc.get("content_type", "application/pdf"),
            "file_size": doc.get("file_size", 0),
            "raw_text": doc.get("raw_text", ""),
            "page_count": doc.get("page_count", 0),
            "document_type": doc.get("document_type", DocumentType.OTHER.value),
            "summary": doc.get("summary"),
            "extracted_fields": doc.get("extracted_fields", {}),
            "status": doc.get("status", DocumentStatus.UPLOADED.value),
            "ai_provider": doc.get("ai_provider"),
            "uploaded_by": doc.get("uploaded_by"),
            "created_at": doc["created_at"],
            "updated_at": doc.get("updated_at", doc["created_at"]),
        }
