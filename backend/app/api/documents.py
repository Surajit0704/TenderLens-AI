"""
Document Management API Router Module.

Exposes REST API endpoints for uploading, listing, retrieving details, and deleting tender documents.
Adheres strictly to thin API route design principles.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Path, Query, Request, UploadFile, status

from app.core.dependencies import get_document_processing_service, get_document_service
from app.schemas.document import (
    DocumentChunkPayload,
    DocumentChunksResponse,
    DocumentDeleteResponse,
    DocumentDetailsResponse,
    DocumentListResponse,
    DocumentMetadata,
    DocumentPreviewResponse,
    DocumentProcessResponse,
    DocumentUploadResponse,
    DocumentUploadResponseData,
)
from app.services.document_processing_service import DocumentProcessingService
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Document Management"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload Tender PDF Document",
    description=(
        "Accepts a PDF document via multipart/form-data upload, validates file type and size constraints, "
        "stores the file securely on disk using atomic temporary file streaming and UUID collision-proof naming, "
        "persists document metadata, and returns the registered metadata model."
    ),
    responses={
        201: {"description": "Document successfully uploaded and registered."},
        400: {"description": "Validation failed (missing file, 0 bytes, or invalid file extension)."},
        413: {"description": "File size exceeds the maximum permitted limit (50 MB)."},
        415: {"description": "Unsupported media type (MIME type must be 'application/pdf')."},
        500: {"description": "Internal server error during file persistence."},
    },
)
async def upload_document(
    request: Request,
    file: UploadFile = File(..., description="Tender document PDF file to upload"),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentUploadResponse:
    """
    Document upload API endpoint handler.
    """
    request_id = getattr(request.state, "request_id", None)
    metadata = await document_service.process_document_upload(file)
    response_data = DocumentUploadResponseData.model_validate(metadata.model_dump())

    return DocumentUploadResponse(
        success=True,
        message="Document uploaded successfully.",
        data=response_data,
        request_id=request_id,
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    status_code=status.HTTP_200_OK,
    summary="List Uploaded Tender Documents",
    description="Retrieves metadata records for all uploaded tender documents, sorted by upload timestamp descending (newest first).",
    responses={
        200: {"description": "Successfully retrieved list of uploaded documents (returns empty list if none exist)."}
    },
)
async def list_documents(
    request: Request,
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentListResponse:
    """
    List documents API endpoint handler.
    """
    request_id = getattr(request.state, "request_id", None)
    documents = document_service.list_documents()

    return DocumentListResponse(
        success=True,
        message=f"Successfully retrieved {len(documents)} document(s).",
        data=documents,
        request_id=request_id,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetailsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Document Details by ID",
    description="Retrieves structural metadata for a specific uploaded tender document by its unique Document UUID identifier.",
    responses={
        200: {"description": "Document details retrieved successfully."},
        400: {"description": "Invalid document UUID format."},
        404: {"description": "Document with the specified ID was not found."},
    },
)
async def get_document_details(
    request: Request,
    document_id: str = Path(..., description="Unique UUID v4 identifier of the document"),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentDetailsResponse:
    """
    Get document details API endpoint handler.
    """
    request_id = getattr(request.state, "request_id", None)
    metadata = document_service.get_document_by_id(document_id)

    return DocumentDetailsResponse(
        success=True,
        message="Document details retrieved successfully.",
        data=metadata,
        request_id=request_id,
    )


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete Document by ID",
    description="Deletes a document's physical file from disk storage and removes its metadata record from the repository.",
    responses={
        200: {"description": "Document file and metadata successfully deleted."},
        400: {"description": "Invalid document UUID format."},
        404: {"description": "Document with the specified ID was not found."},
    },
)
async def delete_document(
    request: Request,
    document_id: str = Path(..., description="Unique UUID v4 identifier of the document to delete"),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentDeleteResponse:
    """
    Delete document API endpoint handler.
    """
    request_id = getattr(request.state, "request_id", None)
    document_service.delete_document(document_id)

    return DocumentDeleteResponse(
        success=True,
        message=f"Document '{document_id}' was deleted successfully.",
        data=None,
        request_id=request_id,
    )


@router.get(
    "/{document_id}/preview",
    response_model=DocumentPreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Preview Extracted Document Text and Page Metadata",
    description=(
        "Parses the uploaded PDF document page-by-page using PyMuPDF (fitz), "
        "extracts raw page text, calculates character/word counts, skips empty pages, "
        "and returns structured page models and document metrics for inspection."
    ),
    responses={
        200: {"description": "Document text and page metadata successfully extracted."},
        400: {"description": "Invalid document UUID format or corrupted/unreadable PDF document."},
        404: {"description": "Document metadata or physical PDF file missing."},
    },
)
async def preview_document_extraction(
    request: Request,
    document_id: str = Path(..., description="Unique UUID v4 identifier of the document to preview"),
    processing_service: DocumentProcessingService = Depends(get_document_processing_service),
) -> DocumentPreviewResponse:
    """
    Read-only preview endpoint handler for PDF text extraction (Sprint 3.1).
    """
    request_id = getattr(request.state, "request_id", None)
    processed_doc = processing_service.process_document(document_id)

    return DocumentPreviewResponse(
        success=True,
        message="Document text extraction preview completed successfully.",
        data=processed_doc,
        request_id=request_id,
    )


@router.get(
    "/{document_id}/chunks",
    response_model=DocumentChunksResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate and Preview Text Chunks for Document",
    description=(
        "Performs text cleaning and recursive character text chunking on extracted PDF text streams. "
        "Returns ordered text chunks and chunk metadata payloads for development and UI inspection (Sprint 3.2)."
    ),
    responses={
        200: {"description": "Text chunks generated successfully."},
        400: {"description": "Invalid document UUID format or unreadable PDF."},
        404: {"description": "Document metadata or physical PDF file missing."},
    },
)
async def preview_document_chunks(
    request: Request,
    document_id: str = Path(..., description="Unique UUID v4 identifier of the document"),
    chunk_size: Optional[int] = Query(default=None, description="Optional override for chunk size in characters"),
    chunk_overlap: Optional[int] = Query(default=None, description="Optional override for chunk overlap in characters"),
    processing_service: DocumentProcessingService = Depends(get_document_processing_service),
) -> DocumentChunksResponse:
    """
    Development endpoint handler for text cleaning and recursive chunking (Sprint 3.2).
    """
    request_id = getattr(request.state, "request_id", None)
    processed_doc = processing_service.process_document_chunks(
        document_id=document_id,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    chunk_payload = DocumentChunkPayload(
        document_id=processed_doc.document_id,
        original_filename=processed_doc.original_filename,
        total_pages=processed_doc.total_pages,
        total_chunks=processed_doc.total_chunks,
        chunk_size=chunk_size or processing_service.chunk_builder.chunk_size,
        chunk_overlap=chunk_overlap or processing_service.chunk_builder.chunk_overlap,
        chunks=processed_doc.chunks,
    )

    return DocumentChunksResponse(
        success=True,
        message=f"Successfully generated {processed_doc.total_chunks} text chunk(s).",
        data=chunk_payload,
        request_id=request_id,
    )


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute Complete Document Processing Ingestion Pipeline",
    description=(
        "Executes the complete document ingestion pipeline (Sprint 3.3): PDF text extraction, text cleaning, "
        "and recursive character chunking. Updates document status (processing -> processed) and returns "
        "the ProcessedDocument along with execution statistics."
    ),
    responses={
        200: {"description": "Document ingestion pipeline executed successfully."},
        400: {"description": "Invalid document UUID format or corrupted/unreadable PDF document."},
        404: {"description": "Document metadata or physical PDF file missing from storage."},
        500: {"description": "Internal server error during pipeline execution."},
    },
)
async def process_document_pipeline(
    request: Request,
    document_id: str = Path(..., description="Unique UUID v4 identifier of the document to process"),
    chunk_size: Optional[int] = Query(default=None, description="Optional override for chunk size in characters"),
    chunk_overlap: Optional[int] = Query(default=None, description="Optional override for chunk overlap in characters"),
    processing_service: DocumentProcessingService = Depends(get_document_processing_service),
) -> DocumentProcessResponse:
    """
    Endpoint handler for executing the complete Document Processing Pipeline (Sprint 3.3).
    """
    request_id = getattr(request.state, "request_id", None)
    pipeline_result = processing_service.execute_pipeline(
        document_id=document_id,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    return DocumentProcessResponse(
        success=True,
        message=f"Document '{document_id}' processed successfully. Generated {pipeline_result.statistics.chunks_generated} chunk(s) in {pipeline_result.statistics.duration_seconds:.4f}s.",
        data=pipeline_result,
        request_id=request_id,
    )
