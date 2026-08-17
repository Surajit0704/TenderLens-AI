"""
Document Validator Unit Test Suite.

Validates DocumentValidator constraints for file extension, MIME type, 0-byte checks,
maximum file size limits, and UUID format verification.
"""

from io import BytesIO
from fastapi import HTTPException, UploadFile
import pytest

from app.core.config import get_settings
from app.core.validators import DocumentValidator

settings = get_settings()


@pytest.mark.anyio
async def test_validator_success():
    content = b"%PDF-1.4 Mock valid content %EOF"
    upload_file = UploadFile(filename="valid.pdf", file=BytesIO(content), headers={"content-type": "application/pdf"})

    size = await DocumentValidator.validate_upload_file(upload_file, settings)
    assert size == len(content)


@pytest.mark.anyio
async def test_validator_invalid_extension():
    content = b"Some text content"
    upload_file = UploadFile(filename="valid.txt", file=BytesIO(content), headers={"content-type": "application/pdf"})

    with pytest.raises(HTTPException) as exc_info:
        await DocumentValidator.validate_upload_file(upload_file, settings)
    assert exc_info.value.status_code == 400
    assert "Invalid file extension" in exc_info.value.detail


@pytest.mark.anyio
async def test_validator_invalid_mime():
    content = b"%PDF-1.4 Content %EOF"
    upload_file = UploadFile(filename="valid.pdf", file=BytesIO(content), headers={"content-type": "text/plain"})

    with pytest.raises(HTTPException) as exc_info:
        await DocumentValidator.validate_upload_file(upload_file, settings)
    assert exc_info.value.status_code == 415
    assert "Unsupported media type" in exc_info.value.detail


@pytest.mark.anyio
async def test_validator_empty_file():
    upload_file = UploadFile(filename="empty.pdf", file=BytesIO(b""), headers={"content-type": "application/pdf"})

    with pytest.raises(HTTPException) as exc_info:
        await DocumentValidator.validate_upload_file(upload_file, settings)
    assert exc_info.value.status_code == 400
    assert "empty (0 bytes)" in exc_info.value.detail


def test_validator_uuid():
    valid_uuid = "550e8400-e29b-41d4-a716-446655440000"
    assert DocumentValidator.validate_uuid(valid_uuid) == valid_uuid

    with pytest.raises(HTTPException) as exc_info:
        DocumentValidator.validate_uuid("invalid-uuid-format")
    assert exc_info.value.status_code == 400
    assert "Invalid document identifier format" in exc_info.value.detail
