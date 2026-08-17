"""
Document Upload Integration Test Suite.

Validates document upload endpoints, validation rules, file persistence, and metadata structures.
"""

from io import BytesIO
from pathlib import Path
from fastapi.testclient import TestClient

from app.core.dependencies import get_settings
from main import app

client = TestClient(app)


def test_successful_pdf_upload():
    """
    Test uploading a valid PDF document returns HTTP 201 and persists file metadata.
    """
    pdf_content = b"%PDF-1.4 Mock PDF file content for testing purposes %EOF"
    file_name = "sample_tender_doc.pdf"

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": (file_name, BytesIO(pdf_content), "application/pdf")},
    )

    assert response.status_code == 201

    payload = response.json()
    assert payload["success"] is True
    assert payload["message"] == "Document uploaded successfully."
    assert payload["request_id"] is not None

    data = payload["data"]
    assert data["original_filename"] == file_name
    assert data["mime_type"] == "application/pdf"
    assert data["file_size"] == len(pdf_content)
    assert data["status"] == "uploaded"
    assert "document_id" in data
    assert "stored_filename" in data
    assert "storage_path" in data

    # Verify file actually exists on filesystem
    saved_file_path = Path(data["storage_path"])
    assert saved_file_path.exists()
    assert saved_file_path.read_bytes() == pdf_content

    # Clean up test file
    if saved_file_path.exists():
        saved_file_path.unlink()


def test_empty_file_upload_rejected():
    """
    Test uploading a 0-byte file is rejected with HTTP 400 Bad Request.
    """
    empty_content = b""

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.pdf", BytesIO(empty_content), "application/pdf")},
    )

    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "empty (0 bytes)" in payload["message"]


def test_invalid_file_extension_rejected():
    """
    Test uploading a file with non-PDF extension is rejected with HTTP 400 Bad Request.
    """
    txt_content = b"Plain text content"

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("document.txt", BytesIO(txt_content), "application/pdf")},
    )

    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "Invalid file extension" in payload["message"]


def test_invalid_mime_type_rejected():
    """
    Test uploading a file with non-PDF MIME type is rejected with HTTP 415 Unsupported Media Type.
    """
    pdf_content = b"%PDF-1.4 Mock PDF content %EOF"

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("document.pdf", BytesIO(pdf_content), "text/plain")},
    )

    assert response.status_code == 415
    payload = response.json()
    assert payload["success"] is False
    assert "Unsupported media type" in payload["message"]


def test_file_size_exceeded_rejected(monkeypatch):
    """
    Test uploading a file exceeding max size threshold is rejected with HTTP 413 Payload Too Large.
    """
    active_settings = get_settings()
    monkeypatch.setattr(active_settings, "MAX_UPLOAD_SIZE_BYTES", 50)

    large_content = b"%PDF-1.4 " + b"X" * 100 + b" %EOF"

    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("large_tender.pdf", BytesIO(large_content), "application/pdf")},
    )

    assert response.status_code == 413
    payload = response.json()
    assert payload["success"] is False
    assert "File size exceeds" in payload["message"]
