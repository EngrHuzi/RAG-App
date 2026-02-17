"""Query-related API schemas."""
from typing import Any

from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    """Source document reference."""

    content: str = Field(..., description="Chunk content")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Chunk metadata")
    score: float | None = Field(None, description="Similarity score")
    page_numbers: list[int] | None = Field(None, description="Page numbers")


class QueryRequest(BaseModel):
    """Query request schema."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Query text",
    )
    stream: bool = Field(default=False, description="Enable streaming response")
    top_k: int | None = Field(None, ge=1, le=20, description="Number of sources to retrieve")


class QueryResponse(BaseModel):
    """Query response schema."""

    answer: str = Field(..., description="Generated answer")
    sources: list[SourceDocument] = Field(default_factory=list, description="Source documents")
    query: str = Field(..., description="Original query")


class ChatMessage(BaseModel):
    """Chat message schema."""

    role: str = Field(..., description="Message role (user/assistant/system)")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Chat completion request schema."""

    messages: list[ChatMessage] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Chat messages",
    )
    stream: bool = Field(default=False, description="Enable streaming response")


class ChatResponse(BaseModel):
    """Chat completion response schema."""

    content: str = Field(..., description="Response content")
    role: str = Field(default="assistant", description="Response role")
