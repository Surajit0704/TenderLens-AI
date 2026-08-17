"""
Document Processing Pipeline Module.

Orchestrates the end-to-end PDF ingestion pipeline (Sprint 3.3):
PDF Opening → Text Extraction → Text Cleaning → Recursive Chunking → Statistics Collection.
Decoupled from vector embeddings and LLM generation. Produces a ProcessedDocument
ready for downstream Sprint 4 consumption.
"""

from datetime import datetime, timezone
from pathlib import Path
import time
from typing import List, Optional

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.validators import DocumentValidator
from app.models.document import (
    DocumentChunk,
    DocumentProcessingResult,
    ExtractedPage,
    ExtractedPageMetadata,
    ProcessedDocument,
    ProcessingStatistics,
)
from app.rag.loader import PDFLoader
from app.rag.splitter import ChunkBuilder
from app.schemas.document import DocumentStatus
from app.storage.document_repository import DocumentRepository
from app.storage.local_storage import LocalStorageManager
from app.utils.text_utils import clean_text

logger = get_logger("rag.pipeline")


class DocumentProcessingPipeline:
    """
    Dedicated orchestration engine that executes the complete document processing workflow:
    1. Validating document ID & retrieving metadata record.
    2. Transitioning status to DocumentStatus.PROCESSING.
    3. Loading PDF via PDFLoader.
    4. Performing page-by-page text extraction.
    5. Normalizing & cleaning text via clean_text.
    6. Splitting text recursively into DocumentChunks via ChunkBuilder.
    7. Collecting pipeline execution statistics and timing metrics.
    8. Transitioning status to DocumentStatus.PROCESSED (or DocumentStatus.FAILED on error).
    """

    def __init__(
        self,
        repository: DocumentRepository,
        storage_manager: LocalStorageManager,
        loader: Optional[PDFLoader] = None,
        chunk_builder: Optional[ChunkBuilder] = None,
        validator: Optional[DocumentValidator] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        """
        Initializes pipeline with repository, storage manager, loader, chunk builder, and validator.
        """
        self.repository = repository
        self.storage_manager = storage_manager
        self.loader = loader or PDFLoader()
        self.settings = settings or get_settings()
        self.chunk_builder = chunk_builder or ChunkBuilder(
            chunk_size=self.settings.CHUNK_SIZE,
            chunk_overlap=self.settings.CHUNK_OVERLAP,
        )
        self.validator = validator or DocumentValidator()

    def run(
        self,
        document_id: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> DocumentProcessingResult:
        """
        Executes the complete document processing pipeline for a given document ID.

        Args:
            document_id: Unique UUID identifier of the target document.
            chunk_size: Optional override for maximum chunk size in characters.
            chunk_overlap: Optional override for chunk overlap in characters.

        Returns:
            DocumentProcessingResult containing ProcessedDocument and ProcessingStatistics.

        Raises:
            HTTPException: 404 Not Found if document or physical file missing.
            HTTPException: 400 Bad Request if document UUID invalid or PDF corrupt/empty.
            HTTPException: 500 Internal Server Error if unexpected pipeline error occurs.
        """
        start_time = time.perf_counter()
        valid_id = self.validator.validate_uuid(document_id)

        logger.info(f"Pipeline Execution Started | Document ID: '{valid_id}'")

        # Step 1: Lookup metadata
        metadata = self.repository.get_by_id(valid_id)
        if not metadata:
            logger.warning(f"Pipeline Failed: Document ID '{valid_id}' not found in repository.")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{valid_id}' was not found.",
            )

        # Step 2: Mark status as PROCESSING
        metadata.status = DocumentStatus.PROCESSING
        self.repository.save(metadata)

        # Step 3: Resolve physical file path
        file_path = Path(metadata.storage_path)
        if not file_path.is_absolute():
            file_path = (self.storage_manager.base_dir / metadata.stored_filename).resolve()

        if not file_path.exists():
            logger.error(f"Pipeline Failed: Physical file missing on disk at '{file_path}'")
            metadata.status = DocumentStatus.FAILED
            self.repository.save(metadata)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Physical PDF file for document '{valid_id}' is missing from storage.",
            )

        try:
            # Step 4: Loading PDF via PDFLoader
            logger.info(f"Loading PDF | ID: {valid_id} | File: '{metadata.original_filename}'")
            pdf_doc = self.loader.open_pdf(file_path)
            total_pages = pdf_doc.page_count

            extracted_pages: List[ExtractedPage] = []
            skipped_empty_count = 0
            total_chars = 0
            total_words = 0
            timestamp_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            try:
                # Step 5: Text Extraction & Cleaning
                raw_pages = self.loader.extract_raw_pages(pdf_doc)
                logger.info(f"Extraction Completed | Raw Pages Parsed: {len(raw_pages)}")

                for page_num, raw_text in raw_pages:
                    cleaned_str = clean_text(raw_text)
                    if not cleaned_str:
                        skipped_empty_count += 1
                        continue

                    char_count = len(cleaned_str)
                    word_count = len(cleaned_str.split())

                    total_chars += char_count
                    total_words += word_count

                    page_meta = ExtractedPageMetadata(
                        document_id=valid_id,
                        page_number=page_num,
                        char_count=char_count,
                        word_count=word_count,
                        extraction_timestamp=timestamp_now,
                    )

                    extracted_page = ExtractedPage(
                        page_number=page_num,
                        text=cleaned_str,
                        metadata=page_meta,
                    )
                    extracted_pages.append(extracted_page)

            finally:
                pdf_doc.close()

            logger.info(
                f"Cleaning Completed | Extracted Pages: {len(extracted_pages)} | "
                f"Skipped Empty Pages: {skipped_empty_count}"
            )

            # Step 6: Recursive Text Chunking
            builder = self.chunk_builder
            if (chunk_size is not None and chunk_size != builder.chunk_size) or (
                chunk_overlap is not None and chunk_overlap != builder.chunk_overlap
            ):
                builder = ChunkBuilder(
                    chunk_size=chunk_size or builder.chunk_size,
                    chunk_overlap=chunk_overlap or builder.chunk_overlap,
                )

            chunks: List[DocumentChunk] = builder.create_chunks_for_pages(extracted_pages)
            total_chunks = len(chunks)
            logger.info(f"Chunking Completed | Total Chunks Generated: {total_chunks}")

            # Step 7: Build ProcessedDocument model
            processed_doc = ProcessedDocument(
                document_id=valid_id,
                original_filename=metadata.original_filename,
                stored_filename=metadata.stored_filename,
                total_pages=total_pages,
                extracted_pages_count=len(extracted_pages),
                skipped_empty_pages=skipped_empty_count,
                total_characters=total_chars,
                total_words=total_words,
                total_chunks=total_chunks,
                pages=extracted_pages,
                chunks=chunks,
                processed_at=timestamp_now,
            )

            # Step 8: Collect execution statistics
            duration = time.perf_counter() - start_time
            avg_chunk_size = (
                sum(c.metadata.char_count for c in chunks) / total_chunks if total_chunks > 0 else 0.0
            )

            stats = ProcessingStatistics(
                duration_seconds=round(duration, 4),
                pages_processed=total_pages,
                extracted_pages_count=len(extracted_pages),
                skipped_empty_pages=skipped_empty_count,
                characters_extracted=total_chars,
                words_extracted=total_words,
                chunks_generated=total_chunks,
                average_chunk_size=round(avg_chunk_size, 2),
                pipeline_version="1.0.0",
            )

            # Step 9: Update metadata status to PROCESSED
            metadata.status = DocumentStatus.PROCESSED
            self.repository.save(metadata)

            logger.info(
                f"Pipeline Completed | ID: {valid_id} | Status: PROCESSED | "
                f"Duration: {duration:.4f}s | Total Chunks: {total_chunks}"
            )

            return DocumentProcessingResult(
                document_id=valid_id,
                status=DocumentStatus.PROCESSED.value,
                document=processed_doc,
                statistics=stats,
                processed_at=timestamp_now,
            )

        except Exception as exc:
            duration = time.perf_counter() - start_time
            logger.error(
                f"Processing Failed | ID: '{valid_id}' | Duration: {duration:.4f}s | Error: {str(exc)}"
            )

            # Update status to FAILED in repository
            try:
                metadata.status = DocumentStatus.FAILED
                self.repository.save(metadata)
            except Exception as repo_err:
                logger.error(f"Failed to update document status to FAILED: {str(repo_err)}")

            if isinstance(exc, HTTPException):
                raise exc
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Document processing pipeline failed for ID '{valid_id}'.",
            )
