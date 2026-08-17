"""
Centralized Document Validator Module.

Provides reusable validation logic for document uploads, file constraints,
and structural identifier formats. Decoupled from API routes and services.
"""

from pathlib import Path
import uuid
from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger("validator.document")


class DocumentValidator:
    """
    Validator component containing static and instance methods for verifying
    document file integrity, MIME constraints, size thresholds, and UUID formats.
    """

    @staticmethod
    async def validate_upload_file(file: UploadFile, settings: Settings) -> int:
        """
        Validates an incoming UploadFile against security and configuration constraints.

        Args:
            file: FastAPI UploadFile object.
            settings: Centralized application Settings instance.

        Returns:
            Calculated file size in bytes if validation passes.

        Raises:
            HTTPException: 400 Bad Request, 413 Content Too Large, or 415 Unsupported Media Type.
        """
        if not file or not file.filename:
            logger.warning("Validation Failed: Missing file or filename in request.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided in the upload request.",
            )

        # 1. Validate File Extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_FILE_EXTENSIONS:
            logger.warning(
                f"Validation Failed: Invalid file extension '{file_ext}'. Allowed: {settings.ALLOWED_FILE_EXTENSIONS}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file extension '{file_ext}'. Only PDF documents (.pdf) are allowed.",
            )

        # 2. Validate MIME Type
        content_type = (file.content_type or "").lower()
        if content_type not in settings.ALLOWED_MIME_TYPES:
            logger.warning(
                f"Validation Failed: Invalid MIME type '{content_type}'. Allowed: {settings.ALLOWED_MIME_TYPES}"
            )
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported media type '{content_type}'. Only 'application/pdf' is permitted.",
            )

        # 3. Check for empty file (0 bytes)
        await file.seek(0)
        content = await file.read()
        file_size = len(content)
        await file.seek(0)  # Reset pointer

        if file_size == 0:
            logger.warning(f"Validation Failed: Uploaded file '{file.filename}' is empty (0 bytes).")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded file is empty (0 bytes).",
            )

        # 4. Validate Maximum Allowed File Size Limit
        if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
            max_mb = settings.MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)
            logger.warning(
                f"Validation Failed: File '{file.filename}' size ({file_size} bytes) exceeds limit ({max_mb:.1f} MB)."
            )
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum permitted limit of {max_mb:.1f} MB.",
            )

        return file_size

    @staticmethod
    def validate_uuid(uuid_string: str) -> str:
        """
        Validates that a string adheres to standard UUID v4 formatting.

        Args:
            uuid_string: Input string to validate.

        Returns:
            Normalized UUID string if valid.

        Raises:
            HTTPException: 400 Bad Request if string is not a valid UUID.
        """
        try:
            val = uuid.UUID(uuid_string)
            return str(val)
        except (ValueError, TypeError, AttributeError):
            logger.warning(f"Validation Failed: Invalid UUID string format '{uuid_string}'.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid document identifier format: '{uuid_string}'. Must be a valid UUID.",
            )
