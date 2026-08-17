"""
Text Cleaning & Recursive Chunking Test Suite (Sprint 3.2).

Validates text_utils.clean_text, ChunkBuilder (RecursiveCharacterTextSplitter),
page-aware chunk metadata generation, query parameter overrides, and GET /api/v1/documents/{document_id}/chunks endpoint.
"""

from io import BytesIO
from pathlib import Path
import uuid
from fastapi.testclient import TestClient
import pytest

from app.core.dependencies import get_document_repository
from app.models.document import ExtractedPage, ExtractedPageMetadata
from app.rag.splitter import ChunkBuilder
from app.utils.text_utils import clean_text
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
            page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_clean_text_normalization():
    """Test clean_text normalizes CRLF, control characters, extra spaces, and multiple newlines."""
    raw_text = "Line 1\r\nLine 2\rLine 3\x00\x07  with   spaces\n\n\n\nLine 4  "
    cleaned = clean_text(raw_text)

    assert "\r" not in cleaned
    assert "\x00" not in cleaned
    assert "\x07" not in cleaned
    assert "   " not in cleaned
    assert "\n\n\n" not in cleaned
    assert cleaned.startswith("Line 1")
    assert cleaned.endswith("Line 4")


def test_chunk_builder_unit():
    """Test ChunkBuilder splits text recursively while preserving page references and metadata."""
    doc_id = str(uuid.uuid4())
    page_text_1 = (
        "SECTION 1: TENDER REQUIREMENT. "
        "The bidder must have at least five years of demonstrated experience in enterprise AI software implementation. "
        "All proposals must include detailed pricing, timelines, and technical architecture specifications."
    )
    page_text_2 = (
        "SECTION 2: FINANCIAL PROPOSAL. "
        "Estimated budget is $1,000,000 USD. "
        "Payment milestones shall be released upon successful completion of sprint deliverables."
    )

    page_1 = ExtractedPage(
        page_number=1,
        text=page_text_1,
        metadata=ExtractedPageMetadata(
            document_id=doc_id,
            page_number=1,
            char_count=len(page_text_1),
            word_count=len(page_text_1.split()),
            extraction_timestamp="2026-08-05T23:00:00Z",
        ),
    )

    page_2 = ExtractedPage(
        page_number=2,
        text=page_text_2,
        metadata=ExtractedPageMetadata(
            document_id=doc_id,
            page_number=2,
            char_count=len(page_text_2),
            word_count=len(page_text_2.split()),
            extraction_timestamp="2026-08-05T23:00:00Z",
        ),
    )

    builder = ChunkBuilder(chunk_size=120, chunk_overlap=20)
    chunks = builder.create_chunks_for_pages([page_1, page_2])

    assert len(chunks) > 0

    # Verify sequential chunk index ordering
    for idx, chunk in enumerate(chunks):
        assert chunk.chunk_index == idx
        assert chunk.document_id == doc_id
        assert chunk.metadata.chunk_id == chunk.chunk_id
        assert chunk.metadata.document_id == doc_id
        assert chunk.metadata.char_count == len(chunk.text)
        assert chunk.metadata.word_count == len(chunk.text.split())
        assert chunk.page_number in (1, 2)

    # Verify Page 1 chunks retain page_number = 1, Page 2 chunks retain page_number = 2
    page_1_chunks = [c for c in chunks if c.page_number == 1]
    page_2_chunks = [c for c in chunks if c.page_number == 2]

    assert len(page_1_chunks) > 0
    assert len(page_2_chunks) > 0


def test_preview_chunks_api_end_to_end():
    """
    Test uploading a PDF document and generating text chunks via GET /api/v1/documents/{document_id}/chunks.
    """
    p1 = "Government Tender Specification Document. Section 1 Scope of Work."
    p2 = "Section 2 Security Requirements and System Compliance Checklist."
    pdf_bytes = create_synthetic_pdf_bytes([p1, p2])
    file_name = "tender_chunk_test.pdf"

    # 1. Upload PDF Document
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": (file_name, BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()["data"]
    doc_id = upload_data["document_id"]
    storage_path = Path(upload_data["storage_path"])

    try:
        # 2. Get Chunks via API
        chunks_res = client.get(f"/api/v1/documents/{doc_id}/chunks")
        assert chunks_res.status_code == 200

        payload = chunks_res.json()
        assert payload["success"] is True
        assert "Successfully generated" in payload["message"]
        assert payload["request_id"] is not None
        assert "error" not in payload

        data = payload["data"]
        assert data["document_id"] == doc_id
        assert data["original_filename"] == file_name
        assert data["total_pages"] == 2
        assert data["total_chunks"] > 0
        assert data["chunk_size"] == 1000
        assert data["chunk_overlap"] == 200

        chunks = data["chunks"]
        assert len(chunks) == data["total_chunks"]
        first_chunk = chunks[0]
        assert first_chunk["document_id"] == doc_id
        assert first_chunk["chunk_index"] == 0
        assert "metadata" in first_chunk
        assert first_chunk["metadata"]["char_count"] > 0
        assert first_chunk["metadata"]["word_count"] > 0

    finally:
        if storage_path.exists():
            storage_path.unlink()


def test_preview_chunks_api_query_params_override():
    """
    Test GET /api/v1/documents/{document_id}/chunks respects custom chunk_size and chunk_overlap query parameters.
    """
    long_text = "\n\n".join([f"Paragraph {i}: " + ("Detailed tender requirement text string. " * 5) for i in range(10)])
    pdf_bytes = create_synthetic_pdf_bytes([long_text])

    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("override_test.pdf", BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()["data"]
    doc_id = upload_data["document_id"]
    storage_path = Path(upload_data["storage_path"])

    try:
        # Request with small chunk_size (100) and overlap (20)
        res = client.get(f"/api/v1/documents/{doc_id}/chunks?chunk_size=100&chunk_overlap=20")
        assert res.status_code == 200

        data = res.json()["data"]
        assert data["chunk_size"] == 100
        assert data["chunk_overlap"] == 20
        assert data["total_chunks"] > 5  # Smaller chunk_size yields more chunks

    finally:
        if storage_path.exists():
            storage_path.unlink()


def test_preview_chunks_api_missing_document_404():
    """Test chunks API returns HTTP 404 for non-existent document UUID."""
    non_existent_uuid = str(uuid.uuid4())
    response = client.get(f"/api/v1/documents/{non_existent_uuid}/chunks")
    assert response.status_code == 404
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"


def test_preview_chunks_api_invalid_uuid_400():
    """Test chunks API returns HTTP 400 for malformed document UUID string."""
    response = client.get("/api/v1/documents/invalid-uuid-string/chunks")
    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "Invalid document identifier format" in payload["message"]
