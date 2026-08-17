"""
Recursive Text Splitter & Chunk Builder Module.

Encapsulates LangChain's RecursiveCharacterTextSplitter to perform configurable,
semantic boundary-preserving text chunking on cleaned PDF page streams.
Strictly decoupled from embeddings and vector store indexing.
"""

from typing import List, Optional, Tuple
import uuid
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.logging import get_logger
from app.models.document import DocumentChunk, ChunkMetadata, ExtractedPage
from app.utils.text_utils import clean_text

logger = get_logger("rag.splitter")


class ChunkBuilder:
    """
    Dedicated component responsible for splitting cleaned page text streams
    into structured DocumentChunk models using RecursiveCharacterTextSplitter.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: Optional[List[str]] = None,
    ) -> None:
        """
        Initializes RecursiveCharacterTextSplitter with configurable size, overlap, and separators.

        Args:
            chunk_size: Maximum character count per chunk.
            chunk_overlap: Overlapping character count between adjacent chunks.
            separators: Hierarchy of split separators. Defaults to ["\n\n", "\n", " ", ""].
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", " ", ""]

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=self.separators,
        )
        logger.info(
            f"ChunkBuilder initialized | ChunkSize: {self.chunk_size} | "
            f"ChunkOverlap: {self.chunk_overlap} | Separators: {self.separators}"
        )

    def _find_offsets(self, full_text: str, chunk_text: str, search_start: int) -> Tuple[int, int]:
        """
        Calculates character start and end offset for chunk text within full page text.
        """
        pos = full_text.find(chunk_text, search_start)
        if pos != -1:
            return pos, pos + len(chunk_text)
        return 0, len(chunk_text)

    def create_chunks_for_pages(self, pages: List[ExtractedPage]) -> List[DocumentChunk]:
        """
        Processes a list of ExtractedPage models, cleaning text and generating structured chunks.

        Args:
            pages: List of ExtractedPage domain models.

        Returns:
            List of ordered DocumentChunk objects.
        """
        chunks: List[DocumentChunk] = []
        global_chunk_index = 0

        logger.info(f"Initiating recursive chunking across {len(pages)} extracted page(s).")

        for page in pages:
            cleaned = clean_text(page.text)
            if not cleaned:
                logger.debug(f"Skipping page {page.page_number} during chunking: Cleaned text is empty.")
                continue

            # Split cleaned page text using LangChain RecursiveCharacterTextSplitter
            raw_chunk_strings = self._splitter.split_text(cleaned)

            search_offset = 0
            for chunk_str in raw_chunk_strings:
                if not chunk_str.strip():
                    continue

                chunk_id = str(uuid.uuid4())
                char_count = len(chunk_str)
                word_count = len(chunk_str.split())

                start_pos, end_pos = self._find_offsets(cleaned, chunk_str, search_offset)
                search_offset = max(search_offset, start_pos + 1)

                meta = ChunkMetadata(
                    chunk_id=chunk_id,
                    document_id=page.metadata.document_id,
                    page_number=page.page_number,
                    chunk_index=global_chunk_index,
                    char_count=char_count,
                    word_count=word_count,
                    start_offset=start_pos,
                    end_offset=end_pos,
                )

                chunk = DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=page.metadata.document_id,
                    page_number=page.page_number,
                    chunk_index=global_chunk_index,
                    text=chunk_str,
                    metadata=meta,
                )

                chunks.append(chunk)
                global_chunk_index += 1

        logger.info(
            f"Chunking Completed | Processed Pages: {len(pages)} | "
            f"Total Chunks Generated: {len(chunks)}"
        )
        return chunks
