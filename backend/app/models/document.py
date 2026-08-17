"""
Document Extracted Domain Models Module.

Defines reusable Pydantic domain models for extracted PDF page text, structural page metadata,
text chunk structures, processing statistics, and pipeline results.
"""

from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ExtractedPageMetadata(BaseModel):
    """
    Metadata associated with a single extracted document page.
    Extensible for downstream chunking and vector index metadata payload enrichment.
    """

    model_config = ConfigDict(extra="ignore")

    document_id: str = Field(
        ...,
        description="Unique UUID identifier of the parent document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    page_number: int = Field(
        ...,
        description="1-indexed physical page number within the original PDF",
        examples=[1],
    )
    char_count: int = Field(
        ...,
        description="Total character count extracted from this page",
        examples=[1250],
    )
    word_count: int = Field(
        ...,
        description="Total word count extracted from this page",
        examples=[185],
    )
    extraction_timestamp: str = Field(
        ...,
        description="ISO 8601 UTC timestamp recording when extraction was performed",
        examples=["2026-08-05T23:00:00Z"],
    )


class ExtractedPage(BaseModel):
    """
    Represents extracted textual content and structural metadata for a single PDF page.
    """

    model_config = ConfigDict(extra="ignore")

    page_number: int = Field(
        ...,
        description="1-indexed physical page number",
        examples=[1],
    )
    text: str = Field(
        ...,
        description="Raw extracted text string from the page",
        examples=["TENDER SPECIFICATION NOTICE..."],
    )
    metadata: ExtractedPageMetadata = Field(
        ...,
        description="Structured metadata for the page",
    )


class ChunkMetadata(BaseModel):
    """
    Structural metadata associated with a single text chunk.
    Preserves document ID and page number references for RAG source citations.
    Extensible for Sprint 4 vector embeddings without schema breaks.
    """

    model_config = ConfigDict(extra="ignore")

    chunk_id: str = Field(
        ...,
        description="Unique UUID v4 identifier for the chunk",
        examples=["f47ac10b-58cc-4372-a567-0e02b2c3d479"],
    )
    document_id: str = Field(
        ...,
        description="Unique UUID identifier of the parent document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    page_number: int = Field(
        ...,
        description="1-indexed physical page number from which the chunk originated",
        examples=[1],
    )
    chunk_index: int = Field(
        ...,
        description="0-indexed global sequence index of the chunk within the document",
        examples=[0],
    )
    char_count: int = Field(
        ...,
        description="Total character length of the chunk text",
        examples=[980],
    )
    word_count: int = Field(
        ...,
        description="Total word count of the chunk text",
        examples=[142],
    )
    start_offset: Optional[int] = Field(
        default=None,
        description="Character start offset in the cleaned page text",
        examples=[0],
    )
    end_offset: Optional[int] = Field(
        default=None,
        description="Character end offset in the cleaned page text",
        examples=[980],
    )
    embedding: Optional[List[float]] = Field(
        default=None,
        description="Vector embedding float array (Extensible placeholder for Sprint 4)",
    )


class DocumentChunk(BaseModel):
    """
    Represents a single text chunk produced by the recursive text splitter (Sprint 3.2).
    """

    model_config = ConfigDict(extra="ignore")

    chunk_id: str = Field(
        ...,
        description="Unique UUID v4 identifier for the chunk",
        examples=["f47ac10b-58cc-4372-a567-0e02b2c3d479"],
    )
    document_id: str = Field(
        ...,
        description="Unique UUID identifier of the parent document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    page_number: int = Field(
        ...,
        description="1-indexed physical page number",
        examples=[1],
    )
    chunk_index: int = Field(
        ...,
        description="0-indexed global sequence index",
        examples=[0],
    )
    text: str = Field(
        ...,
        description="Cleaned text content of the chunk",
        examples=["SECTION 1: ELIGIBILITY REQUIREMENTS..."],
    )
    metadata: ChunkMetadata = Field(
        ...,
        description="Structured metadata payload for the chunk",
    )


class ProcessedDocument(BaseModel):
    """
    Aggregated document model containing parsed pages, generated chunks, and document-level metrics.
    Represents the output of the document ingestion pipeline.
    """

    model_config = ConfigDict(extra="ignore")

    document_id: str = Field(
        ...,
        description="Unique UUID identifier of the document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    original_filename: str = Field(
        ...,
        description="Original client filename",
        examples=["tender_rfp_2026.pdf"],
    )
    stored_filename: str = Field(
        ...,
        description="Collision-proof filename stored on disk",
        examples=["550e8400-e29b-41d4-a716-446655440000_tender_rfp_2026.pdf"],
    )
    total_pages: int = Field(
        ...,
        description="Total physical pages in the PDF document",
        examples=[12],
    )
    extracted_pages_count: int = Field(
        ...,
        description="Number of non-empty pages successfully extracted",
        examples=[10],
    )
    skipped_empty_pages: int = Field(
        ...,
        description="Number of blank or unextractable pages skipped",
        examples=[2],
    )
    total_characters: int = Field(
        ...,
        description="Aggregated character count across all extracted pages",
        examples=[14500],
    )
    total_words: int = Field(
        ...,
        description="Aggregated word count across all extracted pages",
        examples=[2100],
    )
    total_chunks: int = Field(
        default=0,
        description="Total number of text chunks generated by recursive splitter",
        examples=[15],
    )
    pages: List[ExtractedPage] = Field(
        default_factory=list,
        description="List of extracted page models sorted by page number",
    )
    chunks: List[DocumentChunk] = Field(
        default_factory=list,
        description="List of ordered document chunks (Sprint 3.2)",
    )
    processed_at: str = Field(
        ...,
        description="ISO 8601 UTC timestamp recording document processing completion",
        examples=["2026-08-05T23:00:00Z"],
    )


class ProcessingStatistics(BaseModel):
    """
    Execution metrics and timing statistics for document processing pipeline runs (Sprint 3.3).
    """

    model_config = ConfigDict(extra="ignore")

    duration_seconds: float = Field(
        ...,
        description="Total pipeline execution duration in seconds",
        examples=[0.145],
    )
    pages_processed: int = Field(
        ...,
        description="Total physical pages parsed from the PDF",
        examples=[12],
    )
    extracted_pages_count: int = Field(
        ...,
        description="Total non-empty pages extracted",
        examples=[10],
    )
    skipped_empty_pages: int = Field(
        ...,
        description="Total blank pages skipped",
        examples=[2],
    )
    characters_extracted: int = Field(
        ...,
        description="Total characters extracted across all pages",
        examples=[14500],
    )
    words_extracted: int = Field(
        ...,
        description="Total words extracted across all pages",
        examples=[2100],
    )
    chunks_generated: int = Field(
        ...,
        description="Total text chunks generated by splitter",
        examples=[15],
    )
    average_chunk_size: float = Field(
        ...,
        description="Average character length per chunk",
        examples=[966.67],
    )
    pipeline_version: str = Field(
        default="1.0.0",
        description="Semantic version of the Document Processing Pipeline",
        examples=["1.0.0"],
    )


class DocumentProcessingResult(BaseModel):
    """
    Complete output result payload returned by DocumentProcessingPipeline.run().
    Combines ProcessedDocument domain model, execution statistics, and status.
    Directly consumable by Sprint 4 Embedding Engine.
    """

    model_config = ConfigDict(extra="ignore")

    document_id: str = Field(
        ...,
        description="Unique UUID identifier of the document",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    status: str = Field(
        ...,
        description="Document lifecycle status after pipeline run",
        examples=["processed"],
    )
    document: ProcessedDocument = Field(
        ...,
        description="Processed document containing extracted pages and chunks",
    )
    statistics: ProcessingStatistics = Field(
        ...,
        description="Pipeline performance and metric statistics",
    )
    processed_at: str = Field(
        ...,
        description="ISO 8601 UTC timestamp recording pipeline execution completion",
        examples=["2026-08-05T23:00:00Z"],
    )
