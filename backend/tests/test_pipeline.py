"""
Document Processing Pipeline Test Suite (Sprint 3.3).

Validates end-to-end ingestion pipeline execution, status lifecycle transitions (uploaded -> processing -> processed / failed),
execution statistics calculation, corrupt PDF failure handling, and POST /api/v1/documents/{document_id}/process endpoint.
"""

from io import BytesIO
from pathlib import Path
import uuid
from fastapi.testclient import TestClient
import pytest

from app.core.dependencies import get_document_repository
from app.rag.pipeline import DocumentProcessingPipeline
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
    import fitz

    doc = fitz.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            # Add multiline content to prevent fitz text clipping
            lines = text.split("\n")
            y = 50
            for line in lines:
                page.insert_text((50, y), line)
                y += 15
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_process_api_end_to_end():
    """
    Test end-to-end execution of POST /api/v1/documents/{document_id}/process endpoint.
    Verifies HTTP 200 response, status transition to 'processed', and statistics payload.
    """
    p1 = "Government Tender Specification Document.\nSection 1 Scope of Work."
    p2 = "Section 2 Security Requirements and System Compliance Checklist."
    pdf_bytes = create_synthetic_pdf_bytes([p1, p2])
    file_name = "pipeline_test.pdf"

    # 1. Upload PDF Document
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": (file_name, BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["data"]["document_id"]
    storage_path = Path(upload_res.json()["data"]["storage_path"])

    try:
        # Initial status should be 'uploaded'
        details_before = client.get(f"/api/v1/documents/{doc_id}").json()["data"]
        assert details_before["status"] == "uploaded"

        # 2. Trigger Pipeline Process Endpoint
        process_res = client.post(f"/api/v1/documents/{doc_id}/process")
        assert process_res.status_code == 200

        payload = process_res.json()
        assert payload["success"] is True
        assert "processed successfully" in payload["message"]
        assert payload["request_id"] is not None
        assert "error" not in payload

        data = payload["data"]
        assert data["document_id"] == doc_id
        assert data["status"] == "processed"
        assert data["processed_at"] is not None

        # Verify ProcessingStatistics
        stats = data["statistics"]
        assert stats["duration_seconds"] >= 0.0
        assert stats["pages_processed"] == 2
        assert stats["extracted_pages_count"] == 2
        assert stats["skipped_empty_pages"] == 0
        assert stats["characters_extracted"] > 0
        assert stats["words_extracted"] > 0
        assert stats["chunks_generated"] > 0
        assert stats["average_chunk_size"] > 0.0
        assert stats["pipeline_version"] == "1.0.0"

        # Verify ProcessedDocument inside result
        doc = data["document"]
        assert doc["document_id"] == doc_id
        assert doc["total_pages"] == 2
        assert len(doc["chunks"]) == stats["chunks_generated"]

        # 3. Status in Repository should now be updated to 'processed'
        details_after = client.get(f"/api/v1/documents/{doc_id}").json()["data"]
        assert details_after["status"] == "processed"

    finally:
        if storage_path.exists():
            storage_path.unlink()


def test_process_api_custom_chunk_params():
    """
    Test POST /api/v1/documents/{document_id}/process with custom chunk_size and chunk_overlap query params.
    """
    paragraphs = ["Paragraph " + str(i) + " text line.\n" * 5 for i in range(10)]
    pdf_bytes = create_synthetic_pdf_bytes(paragraphs)

    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("custom_pipeline.pdf", BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["data"]["document_id"]
    storage_path = Path(upload_res.json()["data"]["storage_path"])

    try:
        # Trigger pipeline with small chunk_size (100) and overlap (20)
        process_res = client.post(f"/api/v1/documents/{doc_id}/process?chunk_size=100&chunk_overlap=20")
        assert process_res.status_code == 200

        data = process_res.json()["data"]
        assert data["status"] == "processed"
        assert data["statistics"]["chunks_generated"] > 3

    finally:
        if storage_path.exists():
            storage_path.unlink()


def test_process_api_missing_document_404():
    """Test process endpoint returns HTTP 404 for non-existent document UUID."""
    non_existent_uuid = str(uuid.uuid4())
    response = client.post(f"/api/v1/documents/{non_existent_uuid}/process")
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"


def test_process_api_invalid_uuid_400():
    """Test process endpoint returns HTTP 400 for malformed document UUID string."""
    response = client.post("/api/v1/documents/malformed-uuid-string/process")
    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "Invalid document identifier format" in payload["message"]


def test_pipeline_corrupt_pdf_failure_handling():
    """
    Test pipeline execution on a corrupted PDF file updates status to 'failed' in repository.
    """
    corrupt_bytes = b"%PDF-1.4 Corrupted Binary Data Stream Content \xFF\xFE\xFD"
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("corrupt_test.pdf", BytesIO(corrupt_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["data"]["document_id"]
    storage_path = Path(upload_res.json()["data"]["storage_path"])

    try:
        # Attempt to process corrupted PDF
        process_res = client.post(f"/api/v1/documents/{doc_id}/process")
        assert process_res.status_code == 400

        payload = process_res.json()
        assert payload["success"] is False
        assert "corrupted or unreadable" in payload["message"]

        # Verify status in repository was updated to 'failed'
        details = client.get(f"/api/v1/documents/{doc_id}").json()["data"]
        assert details["status"] == "failed"

    finally:
        if storage_path.exists():
            storage_path.unlink()
