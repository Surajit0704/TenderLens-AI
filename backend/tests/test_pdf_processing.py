"""
PDF Parsing & Text Extraction Test Suite (Sprint 3.1).

Validates PyMuPDF (fitz) PDFLoader, text extraction, page-by-page word/char metrics,
empty page handling, corrupted PDF errors, and GET /api/v1/documents/{document_id}/preview endpoint.
"""

from io import BytesIO
from pathlib import Path
import tempfile
import uuid
import fitz
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.dependencies import get_document_repository
from app.rag.loader import PDFLoader
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_repository():
    """Cleans repository records before each test execution."""
    repo = get_document_repository()
    for doc in repo.list_all():
        repo.delete(doc.document_id)
    yield


def create_synthetic_pdf_bytes(page_texts: list[str]) -> bytes:
    """Helper to generate in-memory multi-page PDF bytes using PyMuPDF."""
    doc = fitz.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_pdf_loader_valid_file():
    """Test PDFLoader opens valid PDF and extracts raw pages."""
    loader = PDFLoader()
    pdf_bytes = create_synthetic_pdf_bytes(["Page 1 Content", "Page 2 Content"])

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = Path(tmp.name)

    try:
        doc = loader.open_pdf(tmp_path)
        assert doc.page_count == 2
        raw_pages = loader.extract_raw_pages(doc)
        doc.close()

        assert len(raw_pages) == 2
        assert raw_pages[0] == (1, "Page 1 Content\n")
        assert raw_pages[1] == (2, "Page 2 Content\n")
    finally:
        import gc
        gc.collect()
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except PermissionError:
                pass


def test_pdf_loader_corrupted_file():
    """Test PDFLoader raises HTTP 400 for corrupted PDF file."""
    loader = PDFLoader()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(b"NOT_A_VALID_PDF_FILE_HEADER_AND_BODY")
        tmp_path = Path(tmp.name)

    try:
        with pytest.raises(HTTPException) as exc_info:
            loader.open_pdf(tmp_path)
        assert exc_info.value.status_code == 400
        assert "corrupted" in exc_info.value.detail.lower() or "not a valid pdf" in exc_info.value.detail.lower()
    finally:
        import gc
        gc.collect()
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except PermissionError:
                pass


def test_pdf_loader_missing_file():
    """Test PDFLoader raises HTTP 404 for missing PDF file."""
    loader = PDFLoader()
    missing_path = Path(tempfile.gettempdir()) / "non_existent_file_12345.pdf"

    with pytest.raises(HTTPException) as exc_info:
        loader.open_pdf(missing_path)
    assert exc_info.value.status_code == 404


def test_preview_api_end_to_end_extraction():
    """
    Test uploading a PDF document and requesting text extraction preview via GET /api/v1/documents/{document_id}/preview.
    """
    page_1_text = "Tender Notice Ref 2026-A1. Eligibility criteria requires 5 years experience."
    page_2_text = ""  # Empty page to verify empty page skipping
    page_3_text = "Financial Proposal: Total project value estimated at $500,000 USD."

    pdf_bytes = create_synthetic_pdf_bytes([page_1_text, page_2_text, page_3_text])
    file_name = "test_tender_specification.pdf"

    # 1. Upload PDF Document
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": (file_name, BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    upload_payload = upload_res.json()
    doc_id = upload_payload["data"]["document_id"]
    storage_path = Path(upload_payload["data"]["storage_path"])

    try:
        # 2. Call Preview API Endpoint
        preview_res = client.get(f"/api/v1/documents/{doc_id}/preview")
        assert preview_res.status_code == 200

        preview_payload = preview_res.json()
        assert preview_payload["success"] is True
        assert preview_payload["message"] == "Document text extraction preview completed successfully."
        assert preview_payload["request_id"] is not None
        assert "error" not in preview_payload

        data = preview_payload["data"]
        assert data["document_id"] == doc_id
        assert data["original_filename"] == file_name
        assert data["total_pages"] == 3
        assert data["extracted_pages_count"] == 2
        assert data["skipped_empty_pages"] == 1
        assert data["total_characters"] > 0
        assert data["total_words"] > 0

        # Assert Page Details
        pages = data["pages"]
        assert len(pages) == 2

        # First extracted page (Original Page 1)
        assert pages[0]["page_number"] == 1
        assert "Eligibility criteria" in pages[0]["text"]
        assert pages[0]["metadata"]["page_number"] == 1
        assert pages[0]["metadata"]["document_id"] == doc_id
        assert pages[0]["metadata"]["char_count"] > 0
        assert pages[0]["metadata"]["word_count"] > 0

        # Second extracted page (Original Page 3)
        assert pages[1]["page_number"] == 3
        assert "Financial Proposal" in pages[1]["text"]
        assert pages[1]["metadata"]["page_number"] == 3

    finally:
        # Clean up physical file on disk
        if storage_path.exists():
            storage_path.unlink()


def test_preview_api_missing_document_404():
    """Test preview API returns HTTP 404 for non-existent document UUID."""
    non_existent_uuid = str(uuid.uuid4())
    response = client.get(f"/api/v1/documents/{non_existent_uuid}/preview")
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"


def test_preview_api_invalid_uuid_400():
    """Test preview API returns HTTP 400 for malformed document UUID string."""
    response = client.get("/api/v1/documents/invalid-uuid-string/preview")
    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "Invalid document identifier format" in payload["message"]
