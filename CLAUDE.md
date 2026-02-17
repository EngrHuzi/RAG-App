# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture Overview

This is a production-ready RAG (Retrieval-Augmented Generation) application built with:
- **FastAPI** for the REST API backend
- **LlamaIndex** for document indexing and retrieval
- **Qdrant** as the vector database
- **PostgreSQL** for metadata storage
- **Chainlit** for the conversational UI frontend
- **HuggingFace models** running locally (Phi-3-mini LLM, sentence-transformers embeddings)

### Key Architecture Patterns

**Document Ingestion Flow:**
1. Upload → `IngestionService.ingest_document()` → parses with `DocumentProcessor` → creates chunks → stores in PostgreSQL → embeds → inserts into Qdrant
2. Duplicate detection uses content hash (`compute_content_hash`)
3. Chunking uses LlamaIndex's `SentenceSplitter` (configurable `chunk_size` and `chunk_overlap`)

**Query Flow:**
1. Query → `QueryService.query()` → `RAGEngine.query()` → retrieves similar chunks from Qdrant → LLM generates answer with sources
2. `RAGEngine` is a singleton with lazy-initialized `VectorStoreIndex` and `RetrieverQueryEngine`
3. Source nodes include metadata (filename, page_numbers, document_id, chunk_index)

**Service Layer Pattern:**
- `DocumentService` - CRUD operations for documents (uses `DocumentRepository`, `DocumentChunkRepository`)
- `IngestionService` - Background document processing
- `QueryService` - Query, search, and chat operations

**Singleton Core Components:**
- `document_processor` - Document parsing (PDF/DOCX/TXT)
- `rag_engine` - LlamaIndex orchestration
- `get_embedding_model()` / `get_llm()` - Cached model instances
- `get_qdrant_client()` / `get_async_qdrant_client()` - Qdrant connections

## Common Commands

### Development Setup

```bash
# Install dependencies
uv sync

# Start infrastructure (Qdrant + PostgreSQL)
docker-compose up -d

# Run API server (with hot reload)
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

# Run Chainlit UI (in separate terminal)
uv run chainlit run frontend/chainlit_app.py -w
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test module
pytest tests/test_api/test_health.py
pytest tests/test_core/test_document_processor.py

# Run specific test function
pytest tests/test_api/test_health.py::test_health_endpoint
```

### Code Quality

```bash
# Format code
ruff format app/

# Lint code
ruff check app/

# Type checking
mypy app/
```

### Docker

```bash
# Local development (includes Qdrant + PostgreSQL)
docker-compose up -d

# Production build
docker-compose -f docker-compose.prod.yml up -d

# Rebuild containers
docker-compose up -d --build
```

## Configuration

**Environment variables** are managed via `app/config.py` using `pydantic-settings`. Copy `.env.example` to `.env`:

**Key settings:**
- `DATABASE_URL` - PostgreSQL connection (asyncpg required)
- `QDRANT_URL` - Vector database URL
- `EMBEDDING_MODEL` - Default: `sentence-transformers/all-MiniLM-L6-v2` (384 dims)
- `LLM_MODEL` - Default: `microsoft/Phi-3-mini-4k-instruct`
- `MODEL_QUANTIZATION` - `4bit` (default), `8bit`, or `none`
- `CHUNK_SIZE` / `CHUNK_OVERLAP` - Text splitting configuration
- `TOP_K` - Number of chunks to retrieve

**Model caching:** HuggingFace models are cached to `/app/.cache/huggingface` (or `MODEL_CACHE_DIR`). First run downloads models (~2GB for Phi-3-mini with 4-bit quantization).

## Project Structure

```
app/
├── api/
│   ├── routes/          # FastAPI route handlers (documents.py, query.py, health.py)
│   └── schemas/         # Pydantic models for requests/responses
├── core/
│   ├── embeddings.py    # HuggingFace embedding model wrapper
│   ├── llm.py          # HuggingFace LLM wrapper (supports quantization)
│   ├── document_processor.py  # PDF/DOCX/TXT parsing
│   ├── vector_store.py # Qdrant integration
│   └── rag_engine.py   # LlamaIndex orchestration (singleton)
├── db/
│   ├── models.py       # SQLAlchemy ORM models (Document, DocumentChunk)
│   ├── repositories.py # Database repository pattern
│   └── session.py      # Async database session management
├── services/
│   ├── document_service.py    # Document CRUD
│   ├── ingestion_service.py   # Document processing pipeline
│   └── query_service.py       # Query/search operations
├── utils/
│   ├── logging.py      # Structured logging setup
│   ├── exceptions.py   # Custom exceptions
│   └── validators.py   # Input validation
├── config.py           # Pydantic settings
└── main.py             # FastAPI app entry point
```

## Important Implementation Notes

**Database models:**
- `Document` - Stores metadata (filename, content_hash, file_type, page_count, word_count)
- `DocumentChunk` - Stores individual chunks with `qdrant_id` reference
- Repositories use async SQLAlchemy with `AsyncSession`

**Qdrant integration:**
- Collection auto-created on first use via `ensure_collection_exists()`
- Vector size must match embedding model (384 for all-MiniLM-L6-v2)
- Use `delete_points()` to remove vectors when deleting documents

**Document deletion:**
- Must delete from three places: Qdrant vectors, chunks table, documents table, and filesystem
- `DocumentService.delete_document()` handles this cascade

**Streaming responses:**
- Set `stream=True` in query requests for streaming LLM responses
- Returns `StreamingResponse` object from LlamaIndex

**Model requirements:**
- Phi-3-mini requires ~2GB RAM with 4-bit quantization
- For Railway deployment, recommend 4 workers
- Models run locally - no API costs but higher resource usage

## Deployment Notes

**Railway:**
- Requires Qdrant plugin (native Railway integration)
- Requires PostgreSQL database
- Set `ALLOWED_ORIGINS` to Railway HTTPS URL
- Model cache persists across deployments with volume mount

**Health checks:**
- `/api/v1/health` - Basic health
- `/api/v1/health/ready` - Readiness probe
- `/api/v1/health/live` - Liveness probe
