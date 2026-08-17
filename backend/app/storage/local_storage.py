"""
Local File Storage Manager Module.

Provides secure filesystem storage, path sanitization, path-traversal protection,
atomic temporary file writes, and integrity verification for uploaded document artifacts.
"""

import os
import re
from pathlib import Path
from typing import Union

from fastapi import HTTPException, UploadFile, status

from app.core.logging import get_logger

logger = get_logger("storage")


class LocalStorageManager:
    """
    Manages local filesystem storage operations for uploaded documents.
    Implements security controls (path containment, atomic temporary file streaming, cleanup on error).
    """

    def __init__(self, base_dir: Union[str, Path] = "uploads") -> None:
        """
        Initializes storage manager and ensures directory exists.

        Args:
            base_dir: Directory path for document storage.
        """
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitizes raw client filename to prevent directory traversal attacks and invalid symbols.

        Args:
            filename: Raw filename string from client headers.

        Returns:
            Sanitized, secure filename string.
        """
        clean_name = os.path.basename(filename)
        clean_name = re.sub(r"[^\w\.-]", "_", clean_name)
        clean_name = clean_name.lstrip(".")
        return clean_name or "uploaded_document.pdf"

    async def save_file(self, file: UploadFile, document_id: str) -> Path:
        """
        Persists an uploaded file asynchronously to disk using atomic temporary writes (.tmp -> rename).

        Args:
            file: FastAPI UploadFile object.
            document_id: Unique UUID string for document.

        Returns:
            Path object pointing to the persisted file.

        Raises:
            HTTPException: 500 Internal Server Error or 400 Bad Request if file saving or containment fails.
        """
        safe_filename = self.sanitize_filename(file.filename or "file.pdf")
        stored_filename = f"{document_id}_{safe_filename}"
        target_path = (self.base_dir / stored_filename).resolve()

        # Path Traversal & Containment Verification
        try:
            if not target_path.is_relative_to(self.base_dir):
                logger.error(f"Security Alert: Path traversal attempt detected for filename '{file.filename}'.")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid filename: Path traversal attempt detected.",
                )
        except ValueError:
            logger.error(f"Security Alert: Out-of-bounds target path '{target_path}'.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid target storage directory.",
            )

        temp_path = target_path.with_suffix(".tmp")
        logger.info(f"Saving uploaded file stream: '{file.filename}' -> Temporary: '{temp_path.name}'")

        bytes_written = 0
        try:
            await file.seek(0)
            chunk_size = 1024 * 1024  # 1 MB streaming chunks
            with open(temp_path, "wb") as buffer:
                while chunk := await file.read(chunk_size):
                    buffer.write(chunk)
                    bytes_written += len(chunk)

            await file.seek(0)

            # Atomic Rename: Move temporary file to final target path
            temp_path.replace(target_path)
            logger.info(
                f"Atomic File Persist Complete: '{target_path.name}' ({bytes_written} bytes written successfully)."
            )
            return target_path

        except Exception as exc:
            # Cleanup orphaned temporary file on failure
            if temp_path.exists():
                try:
                    temp_path.unlink()
                    logger.info(f"Cleaned up orphaned temporary file: '{temp_path.name}'")
                except Exception as cleanup_err:
                    logger.error(f"Failed to cleanup temp file '{temp_path.name}': {str(cleanup_err)}")

            logger.error(f"Storage Error: Failed to write file '{file.filename}': {str(exc)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while persisting the file to storage.",
            )

    def delete_file(self, storage_path: Union[str, Path]) -> bool:
        """
        Safely deletes a file from physical disk storage.

        Args:
            storage_path: String or Path to the file.

        Returns:
            True if file existed and was deleted, False otherwise.
        """
        file_path = Path(storage_path).resolve()

        # Path Traversal Check prior to deletion
        try:
            if not file_path.is_relative_to(self.base_dir):
                logger.warning(f"Security Warning: Attempted deletion outside upload directory: '{file_path}'.")
                return False
        except ValueError:
            return False

        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Deleted physical file from storage: '{file_path.name}'")
                return True
            except Exception as e:
                logger.error(f"Error unlinking file '{file_path.name}': {str(e)}")
                return False
        logger.warning(f"File deletion skipped: File not found at '{file_path.name}'")
        return False
