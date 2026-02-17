"""Background document ingestion service."""
import asyncio
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.document_processor import document_processor
from app.core.rag_engine import rag_engine
from app.db.models import Document, DocumentChunk
from app.db.repositories import DocumentChunkRepository, DocumentRepository
from app.utils.exceptions import DocumentProcessingError
from app.utils.logging import get_logger
from app.utils.validators import compute_content_hash

logger = get_logger(__name__)


class IngestionService:
    """Service for background document processing."""

    def __init__(self, db: AsyncSession) -> None:
        """
        Initialize service.

        Args:
            db: Database session
        """
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.chunk_repo = DocumentChunkRepository(db)

    async def ingest_document(
        self,
        file_path: str,
        filename: str,
        content: bytes,
    ) -> Document:
        """
        Ingest document into the system.

        Args:
            file_path: Path to saved file
            filename: Original filename
            content: File content bytes

        Returns:
            Created document
        """
        # Compute content hash
        content_hash = compute_content_hash(content)

        # Check for duplicates
        existing = await self.doc_repo.get_by_content_hash(content_hash)
        if existing:
            logger.info(f"Duplicate document detected: {filename}")
            return existing

        # Get file type
        file_ext = Path(filename).suffix.lower()

        # Parse document
        parsed = await document_processor.parse(content, file_ext)

        # Create document record
        document = Document(
            id=str(uuid.uuid4()),
            filename=filename,
            content_hash=content_hash,
            file_path=file_path,
            file_size=len(content),
            file_type=file_ext,
            title=parsed["metadata"].get("title"),
            author=parsed["metadata"].get("author"),
            subject=parsed["metadata"].get("subject"),
            page_count=parsed["page_count"],
            word_count=parsed["word_count"],
        )
        document = await self.doc_repo.create(document)

        # Create chunks
        nodes = await document_processor.create_llama_documents(
            parsed["text"],
            {"filename": filename, **parsed["metadata"]},
            str(document.id),
        )

        # Add to RAG engine
        await rag_engine.add_documents(nodes)

        # Create chunk records
        chunks = [
            DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=str(document.id),
                chunk_index=i,
                vector_id=node.node_id,
                content=node.text,
                metadata=node.metadata,
            )
            for i, node in enumerate(nodes)
        ]
        await self.chunk_repo.bulk_create(chunks)

        # Update chunk count
        document.chunk_count = len(chunks)
        await self.doc_repo.update(str(document.id), {"chunk_count": len(chunks)})

        logger.info(
            f"Document ingested successfully: {filename} ({len(chunks)} chunks)"
        )

        return document

    async def batch_ingest(
        self,
        files: list[tuple[str, str, bytes]],
    ) -> list[Document]:
        """
        Ingest multiple documents in batch.

        Args:
            files: List of (file_path, filename, content) tuples

        Returns:
            List of created documents
        """
        documents = []

        for file_path, filename, content in files:
            try:
                document = await self.ingest_document(file_path, filename, content)
                documents.append(document)
            except Exception as e:
                logger.error(f"Failed to ingest {filename}: {e}")

        return documents

    async def reindex_document(self, document_id: str) -> Document:
        """
        Re-index an existing document.

        Args:
            document_id: Document UUID

        Returns:
            Updated document
        """
        # Get document
        document = await self.doc_repo.get_by_id(document_id)
        if not document:
            raise DocumentProcessingError(f"Document not found: {document_id}")

        # Read file
        with open(document.file_path, "rb") as f:
            content = f.read()

        # Delete existing chunks
        await self.chunk_repo.delete_by_document_id(document_id)

        # Re-parse and re-index
        return await self.ingest_document(
            document.file_path,
            document.filename,
            content,
        )

    async def get_ingestion_status(self, document_id: str) -> dict[str, Any]:
        """
        Get ingestion status for document.

        Args:
            document_id: Document UUID

        Returns:
            Status information
        """
        document = await self.doc_repo.get_by_id(document_id)
        if not document:
            return {"status": "not_found"}

        chunk_count = await self.chunk_repo.count_by_document(document_id)

        return {
            "status": "completed",
            "document_id": document_id,
            "chunk_count": chunk_count,
            "file_size": document.file_size,
            "created_at": document.created_at.isoformat(),
        }
