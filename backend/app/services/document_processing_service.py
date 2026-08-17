"""
Document Processing Service Module.

Orchestrates document retrieval, PDF page loading, page-by-page text extraction,
text cleaning, recursive text chunking, and end-to-end ingestion pipeline execution (Sprint 3.1, 3.2 & 3.3).
Decoupled from vector stores, embeddings, and LLM providers.
"""

from datetime import datetime, timezone
from pathlib import Path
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
)
from app.rag.loader import PDFLoader
from app.rag.pipeline import DocumentProcessingPipeline
from app.rag.splitter import ChunkBuilder
from app.storage.document_repository import DocumentRepository
from app.storage.local_storage import LocalStorageManager

logger = get_logger("service.document_processing")


class DocumentProcessingService:
    """
    Service responsible for orchestrating document parsing, text extraction,
    text cleaning, recursive chunking, and pipeline execution (Sprint 3.1, 3.2 & 3.3).
    """

    def __init__(
        self,
        repository: DocumentRepository,
        storage_manager: LocalStorageManager,
        loader: Optional[PDFLoader] = None,
        chunk_builder: Optional[ChunkBuilder] = None,
        pipeline: Optional[DocumentProcessingPipeline] = None,
        validator: Optional[DocumentValidator] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        """
        Initializes processing service with repository, storage manager, loader, chunk builder, pipeline, and validator.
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
        self.pipeline = pipeline or DocumentProcessingPipeline(
            repository=self.repository,
            storage_manager=self.storage_manager,
            loader=self.loader,
            chunk_builder=self.chunk_builder,
            validator=self.validator,
            settings=self.settings,
        )

    def process_document(self, document_id: str) -> ProcessedDocument:
        """
        Processes an uploaded PDF document by ID, extracting text page-by-page.

        Args:
            document_id: Unique UUID string of the document.

        Returns:
            ProcessedDocument containing extracted page models and structural metrics.
        """
        valid_id = self.validator.validate_uuid(document_id)
        logger.info(f"Initiating document extraction processing for ID: '{valid_id}'")

        metadata = self.repository.get_by_id(valid_id)
        if not metadata:
            logger.warning(f"Document Processing Failed: Document ID '{valid_id}' not found in repository.")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document with ID '{valid_id}' was not found.",
            )

        file_path = Path(metadata.storage_path)
        if not file_path.is_absolute():
            file_path = (self.storage_manager.base_dir / metadata.stored_filename).resolve()

        if not file_path.exists():
            logger.error(f"Document Processing Failed: File missing on disk at '{file_path}'")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Physical PDF file for document '{valid_id}' is missing from storage.",
            )

        pdf_doc = self.loader.open_pdf(file_path)
        total_pages = pdf_doc.page_count
        logger.info(f"PDF Opened | ID: {valid_id} | File: '{metadata.original_filename}' | Pages: {total_pages}")

        extracted_pages: List[ExtractedPage] = []
        skipped_empty_count = 0
        total_chars = 0
        total_words = 0
        timestamp_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        try:
            raw_pages = self.loader.extract_raw_pages(pdf_doc)

            for page_num, raw_text in raw_pages:
                cleaned_text = raw_text.strip()
                if not cleaned_text:
                    logger.debug(f"Skipping empty page {page_num} in document '{valid_id}'")
                    skipped_empty_count += 1
                    continue

                char_count = len(raw_text)
                word_count = len(raw_text.split())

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
                    text=raw_text,
                    metadata=page_meta,
                )

                extracted_pages.append(extracted_page)

        finally:
            pdf_doc.close()

        extracted_count = len(extracted_pages)
        logger.info(
            f"Extraction Complete | ID: {valid_id} | Total Pages: {total_pages} | "
            f"Extracted: {extracted_count} | Skipped Empty: {skipped_empty_count} | "
            f"Total Chars: {total_chars} | Total Words: {total_words}"
        )

        return ProcessedDocument(
            document_id=valid_id,
            original_filename=metadata.original_filename,
            stored_filename=metadata.stored_filename,
            total_pages=total_pages,
            extracted_pages_count=extracted_count,
            skipped_empty_pages=skipped_empty_count,
            total_characters=total_chars,
            total_words=total_words,
            pages=extracted_pages,
            processed_at=timestamp_now,
        )

    def process_document_chunks(
        self,
        document_id: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> ProcessedDocument:
        """
        Processes an uploaded PDF document, performing text extraction, text cleaning,
        and recursive text chunking (Sprint 3.2).

        Args:
            document_id: Unique UUID string of the document.
            chunk_size: Optional override for max chunk size in characters.
            chunk_overlap: Optional override for chunk overlap in characters.

        Returns:
            ProcessedDocument enriched with ordered DocumentChunk models.
        """
        processed_doc = self.process_document(document_id)

        builder = self.chunk_builder
        if (chunk_size is not None and chunk_size != builder.chunk_size) or (
            chunk_overlap is not None and chunk_overlap != builder.chunk_overlap
        ):
            builder = ChunkBuilder(
                chunk_size=chunk_size or builder.chunk_size,
                chunk_overlap=chunk_overlap or builder.chunk_overlap,
            )

        logger.info(f"Initiating text cleaning and chunking for document ID: '{document_id}'")

        chunks: List[DocumentChunk] = builder.create_chunks_for_pages(processed_doc.pages)

        processed_doc.chunks = chunks
        processed_doc.total_chunks = len(chunks)

        logger.info(
            f"Document Chunking Workflow Complete | ID: {document_id} | "
            f"Total Pages: {processed_doc.total_pages} | Extracted Pages: {processed_doc.extracted_pages_count} | "
            f"Total Chunks: {processed_doc.total_chunks}"
        )

        return processed_doc

    def execute_pipeline(
        self,
        document_id: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> DocumentProcessingResult:
        """
        Executes the end-to-end Document Processing Pipeline (Sprint 3.3).

        Args:
            document_id: Unique UUID identifier of the document.
            chunk_size: Optional override for maximum chunk size in characters.
            chunk_overlap: Optional override for chunk overlap in characters.

        Returns:
            DocumentProcessingResult containing ProcessedDocument and ProcessingStatistics.
        """
        return self.pipeline.run(
            document_id=document_id,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
