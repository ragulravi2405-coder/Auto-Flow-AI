from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel

from app.models.document import DocumentStatus, DocumentType


class ExtractedInvoiceInfo(BaseModel):
    invoice_number: Optional[str] = None
    date: Optional[str] = None
    vendor: Optional[str] = None
    total_amount: Optional[str] = None
    payment_status: Optional[str] = None


class DocumentResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    file_size: int
    raw_text: str = ""
    page_count: int = 0
    document_type: DocumentType
    summary: Optional[str] = None
    extracted_fields: Dict[str, Any] = {}
    status: DocumentStatus
    ai_provider: Optional[str] = None
    uploaded_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
