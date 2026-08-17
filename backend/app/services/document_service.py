"""
Document Business Service Module.

Contains domain business logic for validating, storing, listing, retrieving,
and deleting uploaded tender documents and their metadata records.
Decoupled completely from API route handlers and RAG pipelines.
"""

from datetime import datetime, timezone
from pathlib import Path
import uuid
from typing import List, Optional

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.validators import DocumentValidator
from app.schemas.document import DocumentMetadata, DocumentStatus
from app.storage.document_repository import DocumentRepository, JSONDocumentRepository
from app.storage.local_storage import LocalStorageManager

logger = get_logger("service.document")


class DocumentService:
    """
    Service responsible for managing the complete document ingestion lifecycle:
    1. Delegating validation to DocumentValidator.
    2. Physical file storage orchestration via LocalStorageManager.
    3. Metadata record persistence via DocumentRepository.
    4. Listing, detail retrieval, and safe document deletion.
    """

    def __init__(
        self,
        settings: Settings,
        storage_manager: Optional[LocalStorageManager] = None,
        repository: Optional[DocumentRepository] = None,
        validator: Optional[DocumentValidator] = None,
    ) -> None:
        """
        Initializes service with settings, storage manager, repository, and validator dependencies.
        """
        self.settings = settings
        self.storage_manager = storage_manager or LocalStorageManager(base_dir=settings.upload_path)
        self.repository = repository or JSONDocumentRepository(file_path=settings.metadata_file_path)
        self.validator = validator or DocumentValidator()

    async def validate_document(self, file: UploadFile) -> int:
        """
        Validates uploaded file against security and configuration constraints using DocumentValidator.
        """
        return await self.validator.validate_upload_file(file, self.settings)

    async def process_document_upload(self, file: UploadFile) -> DocumentMetadata:
        """
        Orchestrates full document upload workflow: validation, atomic persistence, and metadata creation.
        """
        logger.info(f"Initiating document upload processing for: '{file.filename}'")

        # Step 1: Validate file constraints
        file_size = await self.validate_document(file)
        document_id = str(uuid.uuid4())

        # Step 2: Atomic file persistence to storage
        saved_path = await self.storage_manager.save_file(file=file, document_id=document_id)
        stored_filename = saved_path.name
        upload_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Step 3: Create Metadata Record
        metadata = DocumentMetadata(
            document_id=document_id,
            original_filename=file.filename or "file.pdf",
            stored_filename=stored_filename,
            file_size=file_size,
            mime_type=file.content_type or "application/pdf",
            status=DocumentStatus.UPLOADED,
            storage_path=str(saved_path.as_posix()),
            upload_timestamp=upload_timestamp,
        )

        # Step 4: Persist metadata to Repository
        self.repository.save(metadata)

        logger.info(
            f"Document Ingestion Successful | ID: {document_id} | "
            f"Filename: '{file.filename}' | Size: {file_size} bytes | Stored: '{saved_path.name}'"
        )

        return metadata

    def list_documents(self) -> List[DocumentMetadata]:
        """
        Retrieves all uploaded document metadata records sorted by upload timestamp (newest first).
        """
        logger.info("Listing all document metadata records.")
        documents = self.repository.list_all()
        documents.sort(key=lambda d: d.upload_timestamp, reverse=True)

        logger.info(f"Retrieved {len(documents)} document metadata record(s).")
        return documents

    def get_document_by_id(self, document_id: str) -> DocumentMetadata:
        """
        Retrieves document metadata by its unique Document ID.
        """
        valid_id = self.validator.validate_uuid(document_id)
        logger.info(f"Fetching document metadata for ID: '{valid_id}'")

        metadata = self.repository.get_by_id(valid_id)
        if not metadata:
            logger.warning(f"Document lookup failed: ID '{valid_id}' not found.")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{valid_id}' was not found.",
            )

        return metadata

    def delete_document(self, document_id: str) -> None:
        """
        Deletes the physical file and metadata record for a document by ID.
        Safely handles missing physical files and prepares for future RAG vector cleanup.
        """
        valid_id = self.validator.validate_uuid(document_id)
        logger.info(f"Initiating deletion workflow for document ID: '{valid_id}'")

        # 1. Fetch metadata (raises 404 if missing)
        metadata = self.get_document_by_id(valid_id)

        # 2. Delete physical file from disk via LocalStorageManager
        self.storage_manager.delete_file(metadata.storage_path)

        # 3. Delete metadata record from Repository
        self.repository.delete(valid_id)

        # (Placeholder for future Sprint 3 RAG artifact cleanup: FAISS index / chunk deletion)

        logger.info(f"Successfully deleted document ID: '{valid_id}'")
