"""Tests for embedding generation."""
import pytest

from app.core.embeddings import get_embedding_model, get_embedding


@pytest.mark.asyncio
async def test_get_embedding_model(embedding_model):
    """Test embedding model initialization."""
    assert embedding_model is not None


@pytest.mark.asyncio
async def test_get_single_embedding():
    """Test single text embedding."""
    text = "This is a test sentence."
    embedding = await get_embedding(text)

    assert isinstance(embedding, list)
    assert len(embedding) > 0
    assert all(isinstance(x, float) for x in embedding)


@pytest.mark.asyncio
async def test_embedding_dimension():
    """Test embedding dimension is consistent."""
    text1 = "First text"
    text2 = "Second text"

    embedding1 = await get_embedding(text1)
    embedding2 = await get_embedding(text2)

    assert len(embedding1) == len(embedding2)
