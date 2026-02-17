"""Query business logic service."""
from typing import Any

from llama_index.core.schema import NodeWithScore

from app.core.rag_engine import rag_engine
from app.core.llm import chat
from app.utils.logging import get_logger

logger = get_logger(__name__)


class QueryService:
    """Service for query operations."""

    async def query(
        self,
        query_text: str,
        stream: bool = False,
        top_k: int | None = None,
    ) -> dict[str, Any]:
        """
        Query documents.

        Args:
            query_text: Query text
            stream: Enable streaming
            top_k: Number of sources

        Returns:
            Query result with answer and sources
        """
        result = await rag_engine.query(query_text, stream=stream)
        return result

    async def search(
        self,
        query_text: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Search for similar documents.

        Args:
            query_text: Query text
            top_k: Number of results

        Returns:
            List of similar documents
        """
        nodes = await rag_engine.search(query_text, top_k)

        results = []
        for node in nodes:
            results.append(
                {
                    "content": node.node.text,
                    "metadata": node.node.metadata,
                    "score": node.score if hasattr(node, "score") else None,
                }
            )

        return results

    async def chat(
        self,
        messages: list[dict[str, str]],
        stream: bool = False,
    ) -> str | Any:
        """
        Chat completion.

        Args:
            messages: Chat messages
            stream: Enable streaming

        Returns:
            Response text or stream
        """
        response = await chat(messages, stream=stream)
        return response

    async def get_answer_with_context(
        self,
        query_text: str,
        document_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Get answer with optional document filtering.

        Args:
            query_text: Query text
            document_ids: Optional list of document IDs to filter

        Returns:
            Answer with sources
        """
        # For now, use standard query
        # In production, implement document filtering
        result = await self.query(query_text, stream=False)

        # Filter sources by document IDs if provided
        if document_ids and result.get("sources"):
            filtered_sources = [
                src
                for src in result["sources"]
                if src.get("metadata", {}).get("document_id") in document_ids
            ]
            result["sources"] = filtered_sources

        return result
