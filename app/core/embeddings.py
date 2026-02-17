"""Embedding generation using HuggingFace models."""
from functools import lru_cache

from llama_index.core.embeddings import BaseEmbedding
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

from app.config import get_settings
from app.utils.exceptions import EmbeddingGenerationError
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


@lru_cache
def get_embedding_model() -> BaseEmbedding:
    """
    Get cached HuggingFace embedding model.

    Returns:
        Configured embedding model

    Raises:
        EmbeddingGenerationError: If model initialization fails
    """
    try:
        logger.info(f"Loading embedding model: {settings.embedding_model}")

        model = HuggingFaceEmbedding(
            model_name=settings.embedding_model,
            device="cpu",  # Use CPU for compatibility
            cache_folder=settings.model_cache_dir,
            embed_batch_size=32,
        )

        logger.info("Embedding model loaded successfully")
        return model

    except Exception as e:
        logger.error(f"Failed to load embedding model: {e}")
        raise EmbeddingGenerationError(f"Failed to initialize embedding model: {e}") from e


async def get_embedding(text: str) -> list[float]:
    """
    Generate embedding for a single text.

    Args:
        text: Text to embed

    Returns:
        Embedding vector
    """
    try:
        model = get_embedding_model()
        embedding = model.get_text_embedding(text)
        return embedding
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        raise EmbeddingGenerationError(f"Failed to generate embedding: {e}") from e


async def get_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple texts.

    Args:
        texts: List of texts to embed

    Returns:
        List of embedding vectors
    """
    try:
        model = get_embedding_model()
        embeddings = model.get_text_embedding_batch(texts)
        return embeddings
    except Exception as e:
        logger.error(f"Failed to generate embeddings: {e}")
        raise EmbeddingGenerationError(f"Failed to generate embeddings: {e}") from e


def get_embedding_dimension() -> int:
    """
    Get the dimension of the embedding model.

    Returns:
        Embedding vector dimension
    """
    return settings.vector_dimension
