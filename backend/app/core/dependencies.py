"""
Dependency Injection Foundation Module.

Provides cached settings and service injection factories for FastAPI routes.
Eliminates global state and enables seamless unit testing via dependency overrides.
"""

from functools import lru_cache
from typing import Optional
from fastapi import Depends, Request

from app.core.config import Settings, get_settings as create_settings
from app.rag.loader import PDFLoader
from app.rag.pipeline import DocumentProcessingPipeline
from app.rag.splitter import ChunkBuilder
from app.services.document_processing_service import DocumentProcessingService
from app.services.document_service import DocumentService
from app.storage.document_repository import DocumentRepository, JSONDocumentRepository
from app.storage.local_storage import LocalStorageManager


@lru_cache()
def get_settings() -> Settings:
    """
    Provides a cached singleton instance of application settings.
    Uses lru_cache to prevent repeated reading of .env file per request.
    """
    return create_settings()


def get_app_start_time(request: Request):
    """
    Retrieves application startup timestamp stored in FastAPI app state.
    """
    return getattr(request.app.state, "start_time", None)


def get_local_storage_manager(
    settings: Optional[Settings] = Depends(get_settings),
) -> LocalStorageManager:
    """
    Dependency provider for LocalStorageManager instance.
    """
    if not isinstance(settings, Settings):
        settings = get_settings()
    return LocalStorageManager(base_dir=settings.upload_path)


def get_document_repository(
    settings: Optional[Settings] = Depends(get_settings),
) -> DocumentRepository:
    """
    Dependency provider for DocumentRepository instance.
    Abstracted to support seamless future migration to SQL (PostgreSQL/SQLite) databases.
    """
    if not isinstance(settings, Settings):
        settings = get_settings()
    return JSONDocumentRepository(file_path=settings.metadata_file_path)


def get_document_service(
    settings: Settings = Depends(get_settings),
    storage_manager: LocalStorageManager = Depends(get_local_storage_manager),
    repository: DocumentRepository = Depends(get_document_repository),
) -> DocumentService:
    """
    Dependency provider for DocumentService instance.
    Injects Settings, LocalStorageManager, and DocumentRepository cleanly.
    """
    return DocumentService(settings=settings, storage_manager=storage_manager, repository=repository)


def get_pdf_loader() -> PDFLoader:
    """
    Dependency provider for PDFLoader instance.
    """
    return PDFLoader()


def get_chunk_builder(
    settings: Settings = Depends(get_settings),
) -> ChunkBuilder:
    """
    Dependency provider for ChunkBuilder instance.
    """
    return ChunkBuilder(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )


def get_document_processing_pipeline(
    settings: Settings = Depends(get_settings),
    repository: DocumentRepository = Depends(get_document_repository),
    storage_manager: LocalStorageManager = Depends(get_local_storage_manager),
    loader: PDFLoader = Depends(get_pdf_loader),
    chunk_builder: ChunkBuilder = Depends(get_chunk_builder),
) -> DocumentProcessingPipeline:
    """
    Dependency provider for DocumentProcessingPipeline instance.
    """
    return DocumentProcessingPipeline(
        repository=repository,
        storage_manager=storage_manager,
        loader=loader,
        chunk_builder=chunk_builder,
        settings=settings,
    )


def get_document_processing_service(
    settings: Settings = Depends(get_settings),
    repository: DocumentRepository = Depends(get_document_repository),
    storage_manager: LocalStorageManager = Depends(get_local_storage_manager),
    loader: PDFLoader = Depends(get_pdf_loader),
    chunk_builder: ChunkBuilder = Depends(get_chunk_builder),
    pipeline: DocumentProcessingPipeline = Depends(get_document_processing_pipeline),
) -> DocumentProcessingService:
    """
    Dependency provider for DocumentProcessingService instance.
    """
    return DocumentProcessingService(
        repository=repository,
        storage_manager=storage_manager,
        loader=loader,
        chunk_builder=chunk_builder,
        pipeline=pipeline,
        settings=settings,
    )


# ---------------------------------------------------------------------------
# Future Service Injection Placeholders (Sprint 3.2+)
# ---------------------------------------------------------------------------


def get_rag_service():
    """Placeholder dependency for future RAG Service."""
    raise NotImplementedError("RAGService is not implemented in Sprint 3.1.")


def get_chat_service():
    """Placeholder dependency for future Chat Service."""
    raise NotImplementedError("ChatService is not implemented in Sprint 3.1.")


def get_summary_service():
    """Placeholder dependency for future Summary Service."""
    raise NotImplementedError("SummaryService is not implemented in Sprint 3.1.")
