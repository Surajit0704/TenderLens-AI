"""
Document Management Integration Test Suite.

Validates document upload, listing, details retrieval by ID, deletion,
and 404 / 400 error handling.
"""

from io import BytesIO
from pathlib import Path
import uuid
import pytest
from fastapi.testclient import TestClient

from app.core.dependencies import get_document_repository
from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_repository():
    """
    Cleans metadata repository records before each test execution.
    """
    repo = get_document_repository()
    for doc in repo.list_all():
        repo.delete(doc.document_id)
    yield


def test_list_documents_empty():
    """
    Test GET /documents returns HTTP 200 and an empty list when no documents exist.
    """
    response = client.get("/api/v1/documents")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True
    assert payload["data"] == []


def test_upload_list_and_get_details():
    """
    Test uploading a document, listing all documents, and fetching details by Document ID.
    """
    pdf_content = b"%PDF-1.4 Tender document sample content %EOF"
    file_name = "tender_notice_2026.pdf"

    # 1. Upload Document
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": (file_name, BytesIO(pdf_content), "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["data"]["document_id"]

    # 2. List Documents
    list_res = client.get("/api/v1/documents")
    assert list_res.status_code == 200
    list_payload = list_res.json()
    assert list_payload["success"] is True
    assert len(list_payload["data"]) == 1
    assert list_payload["data"][0]["document_id"] == doc_id
    assert list_payload["data"][0]["original_filename"] == file_name

    # 3. Get Details by ID
    details_res = client.get(f"/api/v1/documents/{doc_id}")
    assert details_res.status_code == 200
    details_payload = details_res.json()
    assert details_payload["success"] is True
    assert details_payload["data"]["document_id"] == doc_id
    assert details_payload["data"]["original_filename"] == file_name

    # Clean up file on disk
    storage_path = Path(details_payload["data"]["storage_path"])
    if storage_path.exists():
        storage_path.unlink()


def test_get_document_details_404():
    """
    Test GET /documents/{document_id} returns HTTP 404 when document UUID does not exist.
    """
    non_existent_uuid = str(uuid.uuid4())
    response = client.get(f"/api/v1/documents/{non_existent_uuid}")
    assert response.status_code == 404

    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"


def test_get_document_details_invalid_uuid():
    """
    Test GET /documents/{document_id} returns HTTP 400 when document_id is not a valid UUID.
    """
    response = client.get("/api/v1/documents/invalid-uuid-string")
    assert response.status_code == 400

    payload = response.json()
    assert payload["success"] is False
    assert "Invalid document identifier format" in payload["message"]


def test_delete_document_success():
    """
    Test DELETE /documents/{document_id} removes physical file and metadata record.
    """
    pdf_content = b"%PDF-1.4 Mock document for deletion test %EOF"

    # 1. Upload
    upload_res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("doc_to_delete.pdf", BytesIO(pdf_content), "application/pdf")},
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()["data"]
    doc_id = upload_data["document_id"]
    storage_path = Path(upload_data["storage_path"])

    assert storage_path.exists()

    # 2. Delete Document
    delete_res = client.delete(f"/api/v1/documents/{doc_id}")
    assert delete_res.status_code == 200
    delete_payload = delete_res.json()
    assert delete_payload["success"] is True

    # 3. Assert physical file is deleted from disk
    assert not storage_path.exists()

    # 4. Assert subsequent GET details returns 404
    get_res = client.get(f"/api/v1/documents/{doc_id}")
    assert get_res.status_code == 404


def test_delete_document_404():
    """
    Test DELETE /documents/{document_id} returns HTTP 404 when document UUID does not exist.
    """
    non_existent_uuid = str(uuid.uuid4())
    response = client.delete(f"/api/v1/documents/{non_existent_uuid}")
    assert response.status_code == 404

    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "HTTP_404"
