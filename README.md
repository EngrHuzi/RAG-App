# Production-Grade RAG Application

A production-ready Retrieval-Augmented Generation (RAG) application built with FastAPI, LlamaIndex, and Chainlit. Upload documents (PDF, DOCX, TXT), query them using natural language, and receive AI-generated responses with accurate citations.

## Features

- **Document Upload**: Support for PDF, DOCX, and TXT files
- **Semantic Search**: Advanced vector similarity search using Chroma
- **AI-Powered Answers**: Google Gemini 2.5 Flash for fast, accurate responses
- **Source Citations**: Every answer includes source document references
- **Chat Interface**: Beautiful conversational UI with Chainlit
- **Production Ready**: Docker, Docker Hub, Railway deployment
- **Low Resource Usage**: No local LLM required, Chroma runs on disk

## Tech Stack

- **Backend**: FastAPI (async, high-performance)
- **RAG Framework**: LlamaIndex (flexible indexing, retrieval)
- **Vector Database**: Chroma (persistent, disk-based)
- **LLM**: Google Gemini 2.5 Flash (fast API-based inference)
- **Embeddings**: intfloat/e5-small-v2 (local, 384 dimensions)
- **Frontend**: Chainlit (conversational UI)
- **Database**: PostgreSQL (metadata storage)
- **Deployment**: Docker Hub, Railway, Render, AWS, GCP, Azure


## Demo Recording
https://www.loom.com/share/77a54bce9c5f4e509a8f2761245fecdf

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (for local development)
- Google API Key from [AI Studio](https://aistudio.google.com/app/apikey)
- Docker Hub account (for containerized deployment)

### Local Development

1. **Clone and setup**:
   ```bash
   git clone <repo-url>
   cd rag-app
   uv sync
   ```

2. **Set environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your GOOGLE_API_KEY
   ```

3. **Start PostgreSQL** (Chroma is local, no Docker needed):
   ```bash
   docker-compose up -d postgres
   ```

4. **Run API server**:
   ```bash
   uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
   ```

5. **Run Chainlit UI** (in another terminal):
   ```bash
   uv run chainlit run frontend/chainlit_app.py -w
   ```

6. **Access the application**:
   - API: http://localhost:8001
   - API Docs: http://localhost:8001/api/docs
   - Chainlit UI: http://localhost:8000

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Application
APP_ENV=development
ALLOWED_ORIGINS=http://localhost:8000,http://localhost:8001

# Google AI (Required)
GOOGLE_API_KEY=your_google_api_key_here

# Models
LLM_MODEL=models/gemini-2.5-flash
EMBEDDING_MODEL=intfloat/e5-small-v2

# Vector Database (Chroma)
CHROMA_PERSIST_DIRECTORY=./data/chroma_db
CHROMA_COLLECTION_NAME=documents
VECTOR_DIMENSION=384

# Database (local development)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/rag_app

# RAG Settings
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K=5
```

## Usage

### Uploading Documents

**Via API**:
```bash
curl -X POST http://localhost:8001/api/v1/documents/upload \
  -F "file=@document.pdf"
```

**Via Chainlit UI**: Click "Upload Document" button

### Querying Documents

**Via API**:
```bash
curl -X POST http://localhost:8001/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the main topic?"}'
```

**Via Chainlit UI**: Just type your question in the chat!

### Response Format

```json
{
  "answer": "Based on the documents, the main topic is...",
  "sources": [
    {
      "content": "Relevant text chunk...",
      "metadata": {
        "filename": "document.pdf",
        "page_numbers": [1, 2]
      },
      "score": 0.95
    }
  ]
}
```

## Project Structure

```
rag-app/
├── app/
│   ├── api/              # API routes and schemas
│   ├── core/             # RAG engine, embeddings, LLM, vector store
│   ├── db/               # Database models and repositories
│   ├── services/         # Business logic
│   ├── utils/            # Logging, exceptions, validators
│   ├── config.py         # Configuration
│   └── main.py           # FastAPI application
├── frontend/
│   ├── chainlit_app.py   # Chainlit UI
│   └── components/       # UI components
├── tests/                # Test suite
├── data/                 # Chroma DB, models cache, documents
├── Dockerfile            # Production build
├── docker-compose.yml    # Local development (PostgreSQL only)
├── docker-compose.standalone.yml  # Full Docker deployment
├── build-and-push.bat    # Windows build script
├── build-and-push.sh     # Linux/Mac build script
├── DOCKER_DEPLOYMENT.md  # Docker deployment guide
└── pyproject.toml        # Dependencies
```

## Deployment

### Option 1: Docker Hub (Recommended for portability)

1. **Build and push to Docker Hub**:
   ```bash
   # Windows
   build-and-push.bat

   # Linux/Mac
   chmod +x build-and-push.sh
   ./build-and-push.sh
   ```

2. **Pull and run anywhere**:
   ```bash
   docker pull muhammadhuzaifa366/rag-app:latest
   docker run -d \
     -p 8001:8001 \
     -p 8000:8000 \
     -e GOOGLE_API_KEY=your_key \
     -v chroma_data:/app/data/chroma_db \
     muhammadhuzaifa366/rag-app:latest
   ```

See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) for detailed guide.

### Option 2: Railway

1. **Create Railway account** and link GitHub repo

2. **Provision PostgreSQL database**

3. **Configure environment variables** in Railway dashboard:
   ```bash
   DATABASE_URL=postgresql+asyncpg://...
   GOOGLE_API_KEY=your_gemini_api_key
   ALLOWED_ORIGINS=https://your-app.railway.app
   ```

4. **Deploy** - Railway auto-detects Dockerfile

5. **Access** - Railway provides HTTPS URL

### Option 3: Other Platforms

Your Docker image works on ANY platform supporting Docker:
- **Render**: Web Service with Dockerfile
- **AWS**: ECS, EKS, or App Runner
- **Google Cloud**: Cloud Run
- **Azure**: Container Instances
- **Kubernetes**: Use provided Docker image

### Production Considerations

- **Fast LLM**: Gemini 2.5 Flash provides instant responses
- **Low Resource**: No local LLM required (~500MB RAM for app)
- **Scalable**: 2 workers recommended for containerized deployment
- **Chroma Storage**: Use volume mounts for persistence
- **API Costs**: Gemini API has generous free tier, then pay-per-use
- **Estimated cost**: ~$5-10/month infrastructure + API usage

## API Endpoints

### Documents
- `POST /api/v1/documents/upload` - Upload document
- `GET /api/v1/documents` - List all documents
- `GET /api/v1/documents/{id}` - Get document details
- `GET /api/v1/documents/{id}/chunks` - Get document chunks
- `DELETE /api/v1/documents/{id}` - Delete document

### Query
- `POST /api/v1/query` - Query with RAG
- `GET /api/v1/query/search` - Semantic search only
- `POST /api/v1/query/chat` - Chat completion

### Health
- `GET /api/v1/health` - Health check
- `GET /api/v1/health/ready` - Readiness probe
- `GET /api/v1/health/live` - Liveness probe

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific tests
pytest tests/test_api/
pytest tests/test_core/
```

## Configuration

### Models

**Embedding Model**: `intfloat/e5-small-v2`
- Size: ~100MB
- Dimension: 384
- Fast local inference
- Requires "query:" and "passage:" prefixes

**LLM**: `models/gemini-2.5-flash`
- Fast API-based inference
- Context: 1M tokens
- Requires Google API key
- Streaming support

### Alternative Models

**For higher quality embeddings**:
- `intfloat/e5-large-v2` (~450MB, 1024 dims)
- `sentence-transformers/all-mpnet-base-v2` (~400MB, 768 dims)

**For different LLMs**:
- `models/gemini-2.5-pro` - Higher quality, slower
- `models/gemini-1.5-flash` - Previous generation, faster

## Troubleshooting

### Model Download Issues

Embedding models are cached locally at `/app/.cache/huggingface` (or `MODEL_CACHE_DIR`). First run downloads ~100MB.

### Google API Key Issues

If you see API key errors:
1. Verify key at [AI Studio](https://aistudio.google.com/app/apikey)
2. Check `GOOGLE_API_KEY` is set in environment
3. Ensure key has not expired

### Chroma Storage Issues

Chroma stores data in `CHROMA_PERSIST_DIRECTORY`:
- Ensure directory is writable
- Use volume mounts for Docker persistence
- Check disk space for large document sets

### Database Connection Issues

Ensure PostgreSQL is running:
```bash
# Check Docker containers
docker ps | grep postgres

# Check connection
docker exec -it rag-postgres psql -U postgres -c "SELECT 1"
```

## Development

```bash
# Format code
ruff format app/

# Lint code
ruff check app/

# Type checking
mypy app/
```

## License

MIT License - feel free to use for personal or commercial projects.

## Contributing

Contributions welcome! Please open an issue or submit a PR.

## Support

For issues and questions:
- GitHub Issues
- Documentation: [link to docs]
- Email: muhammadhuzaifaai890@gmail.com@example.com

## Acknowledgments

- LlamaIndex for the excellent RAG framework
- Google for Gemini 2.5 Flash API
- HuggingFace for embedding models
- Chroma for the lightweight vector database
- Chainlit for the beautiful UI
- Docker for containerization
