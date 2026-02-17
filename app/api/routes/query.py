"""Query API endpoints for RAG."""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.schemas.query import ChatMessage, ChatRequest, ChatResponse, QueryRequest, QueryResponse, SourceDocument
from app.config import get_settings
from app.core.rag_engine import rag_engine
from app.utils.logging import get_logger
from app.utils.validators import validate_query

router = APIRouter(prefix="/query", tags=["query"])
settings = get_settings()
logger = get_logger(__name__)


@router.post("", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
) -> QueryResponse:
    """
    Query documents using RAG.

    Returns an AI-generated answer with source citations from uploaded documents.
    """
    try:
        # Log incoming request for debugging
        logger.info(f"Received query request: query={request.query!r}, stream={request.stream}, top_k={request.top_k}")

        # Validate query
        validate_query(request.query)

        # Perform query
        result = await rag_engine.query(
            request.query,
            stream=request.stream,
        )

        # Handle streaming
        if result.get("streaming"):
            return StreamingResponse(
                result["answer"],
                media_type="text/event-stream",
            )

        # Convert sources
        sources = [
            SourceDocument(
                content=src["content"],
                metadata=src.get("metadata", {}),
                score=src.get("score"),
                page_numbers=src.get("metadata", {}).get("page_numbers"),
            )
            for src in result.get("sources", [])
        ]

        return QueryResponse(
            answer=result["answer"],
            sources=sources,
            query=request.query,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}",
        )


@router.get("/search")
async def search_documents(
    query: str,
    top_k: int = 5,
) -> dict[str, list[dict]]:
    """
    Search for similar documents without generating an answer.

    Returns the most relevant document chunks based on semantic similarity.
    """
    try:
        validate_query(query)

        # Search
        nodes = await rag_engine.search(query, top_k)

        # Convert results
        results = []
        for node in nodes:
            results.append(
                {
                    "content": node.node.text,
                    "metadata": node.node.metadata,
                    "score": node.score if hasattr(node, "score") else None,
                }
            )

        return {"results": results, "count": len(results)}

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )


@router.post("/chat", response_model=ChatResponse)
async def chat_completion(
    request: ChatRequest,
) -> ChatResponse:
    """
    Chat completion with context from documents.

    Supports multi-turn conversations with message history.
    """
    try:
        from app.core.llm import chat

        # Convert messages
        messages = [
            {"role": msg.role, "content": msg.content} for msg in request.messages
        ]

        # Generate response
        response = await chat(messages, stream=request.stream)

        # Handle streaming
        if request.stream:
            return StreamingResponse(
                response,
                media_type="text/event-stream",
            )

        return ChatResponse(
            content=str(response),
            role="assistant",
        )

    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {str(e)}",
        )


@router.get("/health")
async def query_health() -> dict[str, str]:
    """Query service health check."""
    return {"status": "healthy", "service": "query"}
