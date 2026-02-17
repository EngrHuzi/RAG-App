"""Chroma vector store integration."""
from functools import lru_cache
from typing import Any

import chromadb
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.base.base_retriever import BaseRetriever
from llama_index.core.vector_stores import VectorStoreInfo
from llama_index.vector_stores.chroma import ChromaVectorStore

from app.config import get_settings
from app.utils.exceptions import VectorStoreError
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


@lru_cache
def get_chroma_client() -> chromadb.Client:
    """
    Get cached Chroma client with persistent storage.

    Returns:
        Configured Chroma client

    Raises:
        VectorStoreError: If client initialization fails
    """
    try:
        logger.info(f"Connecting to Chroma at: {settings.chroma_persist_directory}")

        client = chromadb.PersistentClient(path=settings.chroma_persist_directory)

        logger.info("Connected to Chroma successfully")
        return client

    except Exception as e:
        logger.error(f"Failed to connect to Chroma: {e}")
        raise VectorStoreError(f"Failed to connect to Chroma: {e}") from e


async def get_vector_store(collection_name: str | None = None) -> ChromaVectorStore:
    """
    Get LlamaIndex Chroma vector store.

    Args:
        collection_name: Collection name (defaults to settings)

    Returns:
        Configured ChromaVectorStore
    """
    try:
        client = get_chroma_client()
        collection_name = collection_name or settings.chroma_collection_name

        # Chroma auto-creates collection if it doesn't exist
        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        logger.info(f"Chroma collection '{collection_name}' ready")

        return ChromaVectorStore(chroma_collection=collection)

    except Exception as e:
        logger.error(f"Failed to get vector store: {e}")
        raise VectorStoreError(f"Failed to get vector store: {e}") from e


async def create_index(documents: list[Any]) -> VectorStoreIndex:
    """
    Create VectorStoreIndex from documents.

    Args:
        documents: List of LlamaIndex Document objects

    Returns:
        VectorStoreIndex
    """
    try:
        from app.core.embeddings import get_embedding_model

        vector_store = await get_vector_store()
        embed_model = get_embedding_model()

        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        index = VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            embed_model=embed_model,
            show_progress=True,
        )

        return index

    except Exception as e:
        logger.error(f"Failed to create index: {e}")
        raise VectorStoreError(f"Failed to create index: {e}") from e


async def delete_points(vector_ids: list[str]) -> None:
    """
    Delete points from Chroma by IDs.

    Args:
        vector_ids: List of Chroma vector IDs

    Raises:
        VectorStoreError: If deletion fails
    """
    try:
        client = get_chroma_client()
        collection = client.get_collection(settings.chroma_collection_name)

        collection.delete(ids=vector_ids)
        logger.info(f"Deleted {len(vector_ids)} points from Chroma")

    except Exception as e:
        logger.error(f"Failed to delete points: {e}")
        raise VectorStoreError(f"Failed to delete points: {e}") from e


async def delete_collection(collection_name: str | None = None) -> None:
    """
    Delete Chroma collection.

    Args:
        collection_name: Collection name (defaults to settings)

    Raises:
        VectorStoreError: If deletion fails
    """
    try:
        client = get_chroma_client()
        collection_name = collection_name or settings.chroma_collection_name

        client.delete_collection(name=collection_name)
        logger.info(f"Collection {collection_name} deleted successfully")

    except Exception as e:
        logger.error(f"Failed to delete collection: {e}")
        raise VectorStoreError(f"Failed to delete collection: {e}") from e


def get_vector_store_info() -> VectorStoreInfo:
    """
    Get vector store information.

    Returns:
        VectorStoreInfo metadata
    """
    return VectorStoreInfo(
        embedding_dim=settings.vector_dimension,
        text_chunk_size=settings.chunk_size,
    )
