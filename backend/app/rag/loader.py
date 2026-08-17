"""
PDF Document Loader Module.

Provides low-level PyMuPDF (fitz) integration to open, validate, and extract raw page text streams
from PDF files. Strictly decoupled from chunking, embeddings, and higher-level business services.
"""

from pathlib import Path
from typing import List, Tuple, Union
import fitz  # PyMuPDF
from fastapi import HTTPException, status

from app.core.logging import get_logger

logger = get_logger("rag.loader")


class PDFLoader:
    """
    Component responsible for loading PDF files from disk using PyMuPDF (fitz)
    and returning raw page text streams.
    """

    def open_pdf(self, file_path: Union[str, Path]) -> fitz.Document:
        """
        Opens and validates a PDF document file from disk.

        Args:
            file_path: Path to the local PDF file.

        Returns:
            Opened PyMuPDF fitz.Document instance.

        Raises:
            HTTPException: 404 Not Found if file missing on disk.
            HTTPException: 400 Bad Request if PDF file is invalid, empty, or corrupted.
        """
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            logger.error(f"PDF Loading Failed: Physical file not found at path '{path}'")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"PDF document file not found on disk at '{path.name}'.",
            )

        try:
            logger.info(f"Opening PDF document via PyMuPDF: '{path.name}'")
            doc = fitz.open(path)

            if not doc.is_pdf:
                doc.close()
                logger.error(f"PDF Loading Failed: File '{path.name}' is not a valid PDF document.")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File '{path.name}' is not a valid PDF document.",
                )

            if doc.page_count == 0:
                doc.close()
                logger.error(f"PDF Loading Failed: PDF '{path.name}' contains 0 pages.")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"PDF document '{path.name}' is empty (0 pages).",
                )

            logger.info(f"Successfully opened PDF '{path.name}' (Total pages: {doc.page_count}).")
            return doc

        except (fitz.FileDataError, RuntimeError, Exception) as exc:
            if isinstance(exc, HTTPException):
                raise exc
            logger.error(f"Corrupted PDF Exception: Failed to parse '{path.name}' - {str(exc)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Document '{path.name}' is corrupted or unreadable as a PDF.",
            )

    def extract_raw_pages(self, pdf_doc: fitz.Document) -> List[Tuple[int, str]]:
        """
        Extracts raw text streams page-by-page from an opened fitz.Document.

        Args:
            pdf_doc: Opened PyMuPDF fitz.Document object.

        Returns:
            List of tuples (1-indexed page_number, raw_text_string).
        """
        raw_pages: List[Tuple[int, str]] = []

        for page_idx in range(pdf_doc.page_count):
            page_num = page_idx + 1  # 1-indexed page numbering
            try:
                page = pdf_doc.load_page(page_idx)
                text = page.get_text("text") or ""
                raw_pages.append((page_num, text))
            except Exception as e:
                logger.warning(f"Error reading page {page_num} in PDF: {str(e)}")
                raw_pages.append((page_num, ""))

        return raw_pages
