"""RAG engine orchestration using LlamaIndex."""
from typing import Any

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.base.response.schema import StreamingResponse
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers import CompactAndRefine
from llama_index.core.schema import NodeWithScore

from app.config import get_settings
from app.core.embeddings import get_embedding_model
from app.core.llm import get_llm
from app.core.vector_store import get_vector_store
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class RAGEngine:
    """RAG engine for document querying."""

    def __init__(self) -> None:
        """Initialize RAG engine."""
        self._index: VectorStoreIndex | None = None
        self._query_engine: RetrieverQueryEngine | None = None

    async def get_index(self) -> VectorStoreIndex:
        """
        Get or create vector store index.

        Returns:
            VectorStoreIndex
        """
        if self._index is None:
            vector_store = await get_vector_store()
            storage_context = StorageContext.from_defaults(vector_store=vector_store)
            embed_model = get_embedding_model()

            # Create empty index (documents are added separately)
            self._index = VectorStoreIndex.from_documents(
                [],
                storage_context=storage_context,
                embed_model=embed_model,
            )

        return self._index

    async def get_query_engine(self) -> RetrieverQueryEngine:
        """
        Get or create query engine.

        Returns:
            Configured query engine
        """
        if self._query_engine is None:
            index = await self.get_index()
            llm = get_llm()

            # Create retriever
            retriever = index.as_retriever(
                similarity_top_k=settings.top_k,
            )

            # Create response synthesizer
            response_synthesizer = CompactAndRefine(
                llm=llm,
                streaming=settings.streaming,
            )

            # Create query engine
            self._query_engine = RetrieverQueryEngine(
                retriever=retriever,
                response_synthesizer=response_synthesizer,
            )

        return self._query_engine

    async def query(
        self,
        query_text: str,
        stream: bool = False,
    ) -> dict[str, Any]:
        """
        Query the RAG engine.

        Args:
            query_text: Query text
            stream: Whether to stream response

        Returns:
            Dictionary with answer and sources
        """
        try:
            query_engine = await self.get_query_engine()

            if stream:
                # Use sync query for streaming (Chroma is sync)
                response = query_engine.query(query_text, streaming=True)

                # Return streaming response
                return {
                    "answer": response,
                    "sources": [],
                    "streaming": True,
                }
            else:
                # Use sync query (Chroma is synchronous)
                response = query_engine.query(query_text)

                # Extract sources
                sources = []
                if hasattr(response, "source_nodes"):
                    for node in response.source_nodes:
                        sources.append(
                            {
                                "content": node.node.text,
                                "metadata": node.node.metadata,
                                "score": node.score if hasattr(node, "score") else None,
                            }
                        )

                return {
                    "answer": str(response),
                    "sources": sources,
                    "streaming": False,
                }

        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise

    async def add_documents(
        self,
        nodes: list[Any],
    ) -> None:
        """
        Add document nodes to the index.

        Args:
            nodes: List of LlamaIndex Node objects
        """
        try:
            index = await self.get_index()

            # Insert nodes
            for node in nodes:
                index.insert(node)

            logger.info(f"Added {len(nodes)} nodes to index")

        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise

    async def delete_document(self, document_id: str) -> None:
        """
        Delete document from index.

        Args:
            document_id: Document UUID to delete
        """
        try:
            index = await self.get_index()

            # Delete nodes by document_id metadata
            index.delete_ref_doc(
                document_id,
                delete_from_docstore=True,
            )

            logger.info(f"Deleted document {document_id} from index")

        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            raise

    async def search(
        self,
        query_text: str,
        top_k: int | None = None,
    ) -> list[NodeWithScore]:
        """
        Search for similar documents without generating answer.

        Args:
            query_text: Query text
            top_k: Number of results to return

        Returns:
            List of relevant nodes with scores
        """
        try:
            index = await self.get_index()
            retriever = index.as_retriever(
                similarity_top_k=top_k or settings.top_k,
            )

            # Use sync retrieve for Chroma
            nodes = retriever.retrieve(query_text)
            return nodes

        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise

    async def get_document_count(self) -> int:
        """
        Get number of documents in the index.

        Returns:
            Document count
        """
        try:
            index = await self.get_index()
            # This is a simplified implementation
            # In production, you might want to track this in the database
            return index.index_structStruct_dict.get("index_id", 0) if hasattr(index, "index_struct_dict") else 0
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            return 0


# Singleton instance
rag_engine = RAGEngine()
