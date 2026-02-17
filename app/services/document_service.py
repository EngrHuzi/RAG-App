"""Document business logic service."""
import os
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.document_processor import document_processor
from app.core.rag_engine import rag_engine
from app.db.models import Document, DocumentChunk
from app.db.repositories import DocumentChunkRepository, DocumentRepository
from app.utils.exceptions import DocumentProcessingError
from app.utils.logging import get_logger

logger = get_logger(__name__)


class DocumentService:
    """Service for document operations."""

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: Database session
        """
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.chunk_repo = DocumentChunkRepository(db)

    async def get_document(self, document_id: str) -> Document | None:
        """
        Get document by ID.

        Args:
            document_id: Document UUID

        Returns:
            Document or None
        """
        return await self.doc_repo.get_by_id(document_id)

    async def list_documents(
        self,
        skip: int = 0,
        limit: int = 100,
        file_type: str | None = None,
    ) -> list[Document]:
        """
        List documents.

        Args:
            skip: Number to skip
            limit: Max results
            file_type: File type filter

        Returns:
            List of documents
        """
        return await self.doc_repo.list_documents(skip, limit, file_type)

    async def get_document_chunks(
        self,
        document_id: str,
    ) -> list[DocumentChunk]:
        """
        Get chunks for document.

        Args:
            document_id: Document UUID

        Returns:
            List of chunks
        """
        return await self.chunk_repo.get_by_document_id(document_id)

    async def count_documents(self) -> int:
        """
        Count total documents.

        Returns:
            Document count
        """
        return await self.doc_repo.count()

    async def delete_document(self, document_id: str) -> bool:
        """
        Delete document.

        Args:
            document_id: Document UUID

        Returns:
            True if deleted
        """
        from app.core.vector_store import delete_points

        # Get document
        document = await self.doc_repo.get_by_id(document_id)
        if not document:
            return False

        # Get chunks
        chunks = await self.chunk_repo.get_by_document_id(document_id)
        vector_ids = [chunk.vector_id for chunk in chunks]

        # Delete from Chroma
        if vector_ids:
            await delete_points(vector_ids)

        # Delete chunks
        await self.chunk_repo.delete_by_document_id(document_id)

        # Delete document
        await self.doc_repo.delete(document_id)

        # Delete file
        try:
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
        except Exception as e:
            logger.warning(f"Failed to delete file: {e}")

        return True

    async def search_by_metadata(
        self,
        filters: dict[str, Any],
    ) -> list[Document]:
        """
        Search documents by metadata.

        Args:
            filters: Metadata filters

        Returns:
            List of matching documents
        """
        # This is a simplified implementation
        # In production, use SQLAlchemy filters
        documents = await self.doc_repo.list_documents(0, 100)
        return [doc for doc in documents if self._matches_filters(doc, filters)]

    def _matches_filters(self, document: Document, filters: dict[str, Any]) -> bool:
        """Check if document matches metadata filters."""
        for key, value in filters.items():
            if hasattr(document, key):
                if getattr(document, key) != value:
                    return False
        return True
