"""Tests for document processing."""
import pytest

from app.core.document_processor import DocumentProcessor
from app.utils.exceptions import DocumentProcessingError


@pytest.mark.asyncio
async def test_parse_txt():
    """Test TXT parsing."""
    processor = DocumentProcessor()
    content = b"This is a test document.\nIt has multiple lines."

    result = await processor.parse(content, ".txt")

    assert result["text"] is not None
    assert result["word_count"] > 0
    assert result["page_count"] is None


@pytest.mark.asyncio
async def test_parse_invalid_extension():
    """Test parsing invalid file type."""
    processor = DocumentProcessor()
    content = b"Some content"

    with pytest.raises(DocumentProcessingError):
        await processor.parse(content, ".invalid")


@pytest.mark.asyncio
async def test_create_llama_documents():
    """Test LlamaIndex document creation."""
    processor = DocumentProcessor()
    text = "This is a test document. " * 50  # Longer text to ensure chunks

    nodes = await processor.create_llama_documents(
        text,
        {"filename": "test.txt"},
        "test-doc-id",
    )

    assert len(nodes) > 0
    assert all(node.node_id is not None for node in nodes)
