"""Document-related API schemas."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    """Response for document upload."""

    id: str = Field(..., description="Document ID")
    filename: str = Field(..., description="Original filename")
    file_type: str = Field(..., description="File type/extension")
    file_size: int = Field(..., description="File size in bytes")
    chunk_count: int = Field(..., description="Number of chunks created")
    status: str = Field(..., description="Processing status")
    created_at: datetime = Field(..., description="Upload timestamp")

    model_config = {"json_encoders": {datetime: lambda v: v.isoformat()}}


class DocumentResponse(BaseModel):
    """Document details response."""

    id: str
    filename: str
    content_hash: str
    file_size: int
    file_type: str
    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    page_count: int | None = None
    word_count: int | None = None
    chunk_count: int
    metadata: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"json_encoders": {datetime: lambda v: v.isoformat()}}


class DocumentListResponse(BaseModel):
    """Response for document list."""

    documents: list[DocumentResponse]
    total: int
    page: int
    page_size: int


class DocumentDeleteResponse(BaseModel):
    """Response for document deletion."""

    id: str
    status: str
    message: str


class ChunkResponse(BaseModel):
    """Document chunk response."""

    id: str
    document_id: str
    chunk_index: int
    content: str
    page_numbers: list[int] | None = None
    created_at: datetime

    model_config = {"json_encoders": {datetime: lambda v: v.isoformat()}}
