"""SQLAlchemy database models."""
from datetime import UTC, datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
import uuid as py_uuid


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class Document(Base):
    """
    Document model for storing metadata.

    Attributes:
        id: Unique identifier (UUID)
        filename: Original filename
        content_hash: SHA-256 hash of file content
        file_path: Path to stored file
        file_size: File size in bytes
        file_type: File extension/type
        metadata: Additional metadata (JSON)
        created_at: Upload timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(py_uuid.uuid4()),
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    keywords: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_count: Mapped[int | None] = mapped_column(nullable=True)
    word_count: Mapped[int | None] = mapped_column(nullable=True)
    chunk_count: Mapped[int] = mapped_column(default=0, nullable=False)
    doc_metadata: Mapped[dict | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, filename={self.filename}, type={self.file_type})>"

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "id": str(self.id),
            "filename": self.filename,
            "content_hash": self.content_hash,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "title": self.title,
            "author": self.author,
            "subject": self.subject,
            "keywords": self.keywords,
            "page_count": self.page_count,
            "word_count": self.word_count,
            "chunk_count": self.chunk_count,
            "metadata": self.doc_metadata,
            "created_at": self.created_at.astimezone(UTC).isoformat()
            if self.created_at
            else None,
            "updated_at": self.updated_at.astimezone(UTC).isoformat()
            if self.updated_at
            else None,
        }


class DocumentChunk(Base):
    """
    Document chunk model for tracking indexed chunks.

    Attributes:
        id: Unique identifier (UUID)
        document_id: Reference to parent document
        chunk_index: Sequential index of chunk in document
        vector_id: ID in Chroma vector store
        content: Chunk text content
        metadata: Additional metadata (JSON)
        created_at: Creation timestamp
    """

    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(py_uuid.uuid4()),
    )
    document_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(nullable=False)
    vector_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        comment="ID in Chroma vector store",
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    page_numbers: Mapped[list[int] | None] = mapped_column(Text, nullable=True)
    chunk_metadata: Mapped[dict | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, index={self.chunk_index})>"

    def to_dict(self) -> dict:
        """Convert model to dictionary."""
        return {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "chunk_index": self.chunk_index,
            "vector_id": self.vector_id,
            "content": self.content,
            "page_numbers": self.page_numbers,
            "metadata": self.chunk_metadata,
            "created_at": self.created_at.astimezone(UTC).isoformat()
            if self.created_at
            else None,
        }
