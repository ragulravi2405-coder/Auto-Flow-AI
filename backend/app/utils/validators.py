import re
from pathlib import Path
from typing import Tuple

from bson import ObjectId
from fastapi import HTTPException, status

ALLOWED_PDF_EXTENSIONS = {".pdf"}
ALLOWED_PDF_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "binary/octet-stream"}
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def parse_object_id(value: str, field_name: str = "id") -> ObjectId:
    """Validate and convert a string into a MongoDB ObjectId."""
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {field_name} format.",
        )
    return ObjectId(value)


def sanitize_filename(filename: str) -> str:
    """Return a safe basename free of path traversal characters."""
    base = Path(filename or "document.pdf").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned or "document.pdf"


def validate_pdf_upload(
    filename: str,
    content_type: str,
    content_bytes: bytes,
    max_bytes: int,
) -> Tuple[str, int]:
    """Validate uploaded PDF filename, content type, magic bytes, and size."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_PDF_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files (.pdf) are supported.",
        )

    if content_type and content_type.lower() not in ALLOWED_PDF_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{content_type}'. Expected application/pdf.",
        )

    size = len(content_bytes)
    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if size > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {limit_mb} MB.",
        )

    if not content_bytes.lstrip().startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content is not a valid PDF document.",
        )

    return safe_name, size
