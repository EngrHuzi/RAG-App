"""Database repositories for CRUD operations."""
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document, DocumentChunk
from app.utils.exceptions import DatabaseError


class DocumentRepository:
    """Repository for Document CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize repository.

        Args:
            session: Database session
        """
        self.session = session

    async def create(self, document: Document) -> Document:
        """
        Create a new document.

        Args:
            document: Document instance to create

        Returns:
            Created document
        """
        try:
            self.session.add(document)
            await self.session.flush()
            await self.session.refresh(document)
            return document
        except Exception as e:
            raise DatabaseError(f"Failed to create document: {e}") from e

    async def get_by_id(self, document_id: str) -> Document | None:
        """
        Get document by ID.

        Args:
            document_id: Document UUID

        Returns:
            Document or None if not found
        """
        try:
            result = await self.session.execute(
                select(Document).where(Document.id == document_id)
            )
            return result.scalars().first()
        except Exception as e:
            raise DatabaseError(f"Failed to get document: {e}") from e

    async def get_by_content_hash(self, content_hash: str) -> Document | None:
        """
        Get document by content hash.

        Args:
            content_hash: SHA-256 content hash

        Returns:
            Document or None if not found
        """
        try:
            result = await self.session.execute(
                select(Document).where(Document.content_hash == content_hash)
            )
            return result.scalars().first()
        except Exception as e:
            raise DatabaseError(f"Failed to get document by hash: {e}") from e

    async def list_documents(
        self,
        skip: int = 0,
        limit: int = 100,
        file_type: str | None = None,
    ) -> list[Document]:
        """
        List all documents with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            file_type: Optional file type filter

        Returns:
            List of documents
        """
        try:
            query = select(Document).order_by(Document.created_at.desc())

            if file_type:
                query = query.where(Document.file_type == file_type)

            query = query.offset(skip).limit(limit)

            result = await self.session.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            raise DatabaseError(f"Failed to list documents: {e}") from e

    async def update(self, document_id: str, updates: dict[str, Any]) -> Document | None:
        """
        Update document.

        Args:
            document_id: Document UUID
            updates: Dictionary of fields to update

        Returns:
            Updated document or None if not found
        """
        try:
            await self.session.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(**updates)
                .returning(Document)
            )
            await self.session.flush()
            return await self.get_by_id(document_id)
        except Exception as e:
            raise DatabaseError(f"Failed to update document: {e}") from e

    async def delete(self, document_id: str) -> bool:
        """
        Delete document.

        Args:
            document_id: Document UUID

        Returns:
            True if deleted, False if not found
        """
        try:
            result = await self.session.execute(
                delete(Document).where(Document.id == document_id)
            )
            await self.session.flush()
            return result.rowcount > 0
        except Exception as e:
            raise DatabaseError(f"Failed to delete document: {e}") from e

    async def count(self) -> int:
        """
        Count total documents.

        Returns:
            Total number of documents
        """
        try:
            result = await self.session.execute(select(func.count(Document.id)))
            return result.scalar() or 0
        except Exception as e:
            raise DatabaseError(f"Failed to count documents: {e}") from e


class DocumentChunkRepository:
    """Repository for DocumentChunk CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize repository.

        Args:
            session: Database session
        """
        self.session = session

    async def create(self, chunk: DocumentChunk) -> DocumentChunk:
        """
        Create a new chunk.

        Args:
            chunk: DocumentChunk instance to create

        Returns:
            Created chunk
        """
        try:
            self.session.add(chunk)
            await self.session.flush()
            await self.session.refresh(chunk)
            return chunk
        except Exception as e:
            raise DatabaseError(f"Failed to create chunk: {e}") from e

    async def bulk_create(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        """
        Create multiple chunks at once.

        Args:
            chunks: List of DocumentChunk instances

        Returns:
            List of created chunks
        """
        try:
            self.session.add_all(chunks)
            await self.session.flush()
            return chunks
        except Exception as e:
            raise DatabaseError(f"Failed to bulk create chunks: {e}") from e

    async def get_by_document_id(
        self, document_id: str
    ) -> list[DocumentChunk]:
        """
        Get all chunks for a document.

        Args:
            document_id: Document UUID

        Returns:
            List of chunks
        """
        try:
            result = await self.session.execute(
                select(DocumentChunk)
                .where(DocumentChunk.document_id == document_id)
                .order_by(DocumentChunk.chunk_index)
            )
            return list(result.scalars().all())
        except Exception as e:
            raise DatabaseError(f"Failed to get chunks: {e}") from e

    async def get_by_qdrant_id(self, qdrant_id: str) -> DocumentChunk | None:
        """
        Get chunk by Qdrant ID.

        Args:
            qdrant_id: Qdrant point ID

        Returns:
            DocumentChunk or None if not found
        """
        try:
            result = await self.session.execute(
                select(DocumentChunk).where(DocumentChunk.qdrant_id == qdrant_id)
            )
            return result.scalars().first()
        except Exception as e:
            raise DatabaseError(f"Failed to get chunk by Qdrant ID: {e}") from e

    async def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all chunks for a document.

        Args:
            document_id: Document UUID

        Returns:
            Number of chunks deleted
        """
        try:
            result = await self.session.execute(
                delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
            )
            await self.session.flush()
            return result.rowcount
        except Exception as e:
            raise DatabaseError(f"Failed to delete chunks: {e}") from e

    async def count_by_document(self, document_id: str) -> int:
        """
        Count chunks for a document.

        Args:
            document_id: Document UUID

        Returns:
            Number of chunks
        """
        try:
            result = await self.session.execute(
                select(func.count(DocumentChunk.id)).where(
                    DocumentChunk.document_id == document_id
                )
            )
            return result.scalar() or 0
        except Exception as e:
            raise DatabaseError(f"Failed to count chunks: {e}") from e
