"""
Document Repository Storage Abstraction Module.

Provides an abstract repository pattern for document metadata persistence,
along with a thread-safe JSON file storage implementation for Phase 1.
Enables seamless future migration to SQL (PostgreSQL/SQLite) or NoSQL databases.
"""

from abc import ABC, abstractmethod
import json
import threading
from pathlib import Path
from typing import Dict, List, Optional, Union

from app.core.logging import get_logger
from app.schemas.document import DocumentMetadata

logger = get_logger("repository.document")


class DocumentRepository(ABC):
    """
    Abstract Base Class defining the Document Repository contract.
    Decouples storage backend implementation details from business services.
    """

    @abstractmethod
    def save(self, metadata: DocumentMetadata) -> DocumentMetadata:
        """Saves or updates a document metadata record."""
        pass

    @abstractmethod
    def get_by_id(self, document_id: str) -> Optional[DocumentMetadata]:
        """Retrieves a document metadata record by its unique ID."""
        pass

    @abstractmethod
    def list_all(self) -> List[DocumentMetadata]:
        """Retrieves all stored document metadata records."""
        pass

    @abstractmethod
    def delete(self, document_id: str) -> bool:
        """Deletes a document metadata record by ID. Returns True if deleted."""
        pass


class JSONDocumentRepository(DocumentRepository):
    """
    Thread-safe JSON file-backed implementation of DocumentRepository.
    Persists document metadata as a dictionary in a local JSON file.
    """

    def __init__(self, file_path: Union[str, Path] = "data/metadata.json") -> None:
        """
        Initializes repository and ensures storage file and parent directories exist.

        Args:
            file_path: Path to the JSON metadata file.
        """
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

        # Initialize file if missing
        if not self.file_path.exists():
            self._write_store({})

    def _read_store(self) -> Dict[str, dict]:
        """Reads and parses raw metadata dictionary from JSON file."""
        with self._lock:
            if not self.file_path.exists():
                return {}
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if not content:
                        return {}
                    return json.loads(content)
            except Exception as e:
                logger.error(f"Failed to read metadata file '{self.file_path}': {str(e)}")
                return {}

    def _write_store(self, data: Dict[str, dict]) -> None:
        """Atomically writes metadata dictionary to JSON file."""
        with self._lock:
            temp_path = self.file_path.with_suffix(".tmp")
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            temp_path.replace(self.file_path)

    def save(self, metadata: DocumentMetadata) -> DocumentMetadata:
        """
        Saves or updates a document metadata record.

        Args:
            metadata: DocumentMetadata Pydantic model instance.

        Returns:
            Saved DocumentMetadata instance.
        """
        store = self._read_store()
        store[metadata.document_id] = metadata.model_dump()
        self._write_store(store)
        logger.info(f"Metadata saved for document ID: {metadata.document_id}")
        return metadata

    def get_by_id(self, document_id: str) -> Optional[DocumentMetadata]:
        """
        Retrieves a document metadata record by document_id.

        Args:
            document_id: Document UUID string.

        Returns:
            DocumentMetadata instance if found, else None.
        """
        store = self._read_store()
        record = store.get(document_id)
        if record:
            return DocumentMetadata.model_validate(record)
        return None

    def list_all(self) -> List[DocumentMetadata]:
        """
        Retrieves all stored document metadata records.

        Returns:
            List of DocumentMetadata instances.
        """
        store = self._read_store()
        results = []
        for record in store.values():
            try:
                results.append(DocumentMetadata.model_validate(record))
            except Exception as e:
                logger.error(f"Error validating metadata record: {str(e)}")
        return results

    def delete(self, document_id: str) -> bool:
        """
        Deletes a document metadata record by ID.

        Args:
            document_id: Document UUID string.

        Returns:
            True if record existed and was deleted, False otherwise.
        """
        store = self._read_store()
        if document_id in store:
            del store[document_id]
            self._write_store(store)
            logger.info(f"Metadata deleted for document ID: {document_id}")
            return True
        logger.warning(f"Metadata deletion requested for missing document ID: {document_id}")
        return False
