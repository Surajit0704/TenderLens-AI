"""
Document Schemas Module.

Defines Pydantic models, status enums, and API response wrappers for document management.
Prepared for integration into downstream RAG indexing and document processing pipelines.
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.document import (
    DocumentChunk,
    DocumentProcessingResult,
    ProcessedDocument,
)
from app.schemas.base import SuccessResponse


class DocumentStatus(str, Enum):
    """
    Lifecycle status enumeration for document processing pipelines.
    Extensible for future RAG processing phases.
    """

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    """
    Document Metadata model containing structural properties of an uploaded PDF file.
    Reused across storage, DocumentRepository, DocumentService, and future RAG loaders.
    Supports future extension via ConfigDict(extra="ignore").
    """

    model_config = ConfigDict(extra="ignore")

    document_id: str = Field(
        ...,
        description="Unique UUID v4 identifier for the document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    original_filename: str = Field(
        ...,
        description="Original name of the uploaded file as provided by the client",
        examples=["tender_rfp_2026.pdf"],
    )
    stored_filename: str = Field(
        ...,
        description="Collision-proof sanitized filename used on local storage",
        examples=["550e8400-e29b-41d4-a716-446655440000_tender_rfp_2026.pdf"],
    )
    file_size: int = Field(
        ...,
        description="Exact file size in bytes",
        examples=[1048576],
    )
    mime_type: str = Field(
        ...,
        description="Validated MIME type of the document",
        examples=["application/pdf"],
    )
    status: DocumentStatus = Field(
        default=DocumentStatus.UPLOADED,
        description="Lifecycle processing status of the document",
        examples=[DocumentStatus.UPLOADED],
    )
    storage_path: str = Field(
        ...,
        description="Relative or absolute filesystem storage path",
        examples=["uploads/550e8400-e29b-41d4-a716-446655440000_tender_rfp_2026.pdf"],
    )
    upload_timestamp: str = Field(
        ...,
        description="ISO 8601 UTC timestamp recording when document was persisted",
        examples=["2026-08-02T20:57:10Z"],
    )


class DocumentUploadResponseData(DocumentMetadata):
    """Payload model returned inside StandardResponse on successful upload."""

    pass


class DocumentUploadResponse(SuccessResponse[DocumentUploadResponseData]):
    """Standardized response envelope for POST /documents/upload."""

    pass


class DocumentListResponse(SuccessResponse[List[DocumentMetadata]]):
    """Standardized response envelope for GET /documents."""

    pass


class DocumentDetailsResponse(SuccessResponse[DocumentMetadata]):
    """Standardized response envelope for GET /documents/{document_id}."""

    pass


class DocumentDeleteResponse(SuccessResponse[None]):
    """Standardized response envelope for DELETE /documents/{document_id}."""

    pass


class DocumentPreviewResponse(SuccessResponse[ProcessedDocument]):
    """Standardized response envelope for GET /documents/{document_id}/preview."""

    pass


class DocumentChunkPayload(BaseModel):
    """
    Data payload model for GET /documents/{document_id}/chunks endpoint.
    Exposes document metrics and generated text chunks.
    """

    model_config = ConfigDict(extra="ignore")

    document_id: str = Field(..., description="Unique UUID identifier of the document")
    original_filename: str = Field(..., description="Original client filename")
    total_pages: int = Field(..., description="Total physical pages in the PDF document")
    total_chunks: int = Field(..., description="Total number of text chunks generated")
    chunk_size: int = Field(..., description="Configured max character length per chunk")
    chunk_overlap: int = Field(..., description="Configured character overlap between chunks")
    chunks: List[DocumentChunk] = Field(default_factory=list, description="Ordered list of text chunks")


class DocumentChunksResponse(SuccessResponse[DocumentChunkPayload]):
    """Standardized response envelope for GET /documents/{document_id}/chunks."""

    pass


class DocumentProcessResponse(SuccessResponse[DocumentProcessingResult]):
    """Standardized response envelope for POST /documents/{document_id}/process."""

    pass
