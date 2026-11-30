import fitz
import pytest


def _build_sample_invoice_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "INVOICE",
        "Invoice Number: INV-2026-0842",
        "Date: 2026-11-15",
        "Vendor: CloudScale Technologies Inc.",
        "Total Amount: $2,450.00",
        "Payment Status: Pending",
    ]
    y = 72
    for line in lines:
        page.insert_text((72, y), line)
        y += 22
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.mark.asyncio
async def test_document_upload_and_invoice_extraction(client, auth_headers, tmp_path, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()

    pdf_bytes = _build_sample_invoice_pdf()
    upload_res = await client.post(
        "/api/documents/upload",
        files={"file": ("invoice_nov_2026.pdf", pdf_bytes, "application/pdf")},
        headers=auth_headers,
    )
    assert upload_res.status_code == 201
    doc_data = upload_res.json()
    assert doc_data["status"] == "Processed"
    assert doc_data["document_type"] == "Invoice"
    assert doc_data["page_count"] == 1
    assert doc_data["extracted_fields"]["invoice_number"] == "INV-2026-0842"
    assert doc_data["extracted_fields"]["vendor"] == "CloudScale Technologies Inc."
    assert doc_data["extracted_fields"]["total_amount"] == "$2,450.00"
    assert doc_data["extracted_fields"]["payment_status"] == "Pending"

    list_res = await client.get("/api/documents?document_type=Invoice", headers=auth_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_document_rejects_invalid_file_type(client, auth_headers):
    res = await client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
        headers=auth_headers,
    )
    assert res.status_code == 400
