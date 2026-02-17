# Multi-stage Dockerfile for production RAG application
# Optimized for: Gemini 2.5 Flash + Chroma + e5-small-v2

# Stage 1: Base dependencies
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies for sentence-transformers (embeddings)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libssl-dev \
    libffi-dev \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Stage 2: Dependencies
FROM base AS dependencies

# Install uv package manager
RUN pip install --no-cache-dir uv

# Copy pyproject.toml and uv.lock
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-dev

# Stage 3: Development dependencies
FROM dependencies AS dev

# Install development dependencies
RUN uv sync --frozen

# Stage 4: Builder
FROM dependencies AS builder

# Copy application code
COPY . .

# Install remaining dependencies
RUN uv sync --frozen

# Stage 5: Production runtime
FROM base AS runtime

# Install uv
RUN pip install --no-cache-dir uv

# Create directories for data and models
RUN mkdir -p /app/data/models /app/data/documents /app/data/chroma_db

# Set model cache environment variables
ENV TRANSFORMERS_CACHE=/app/data/models \
    HF_HOME=/app/data/models \
    HUGGINGFACE_HUB_CACHE=/app/data/models

# Copy dependencies from builder stage
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY --from=builder /app /app

# Ensure Python can find installed packages
ENV PATH="/app/.venv/bin:$PATH"

# Expose ports
# 8001 for FastAPI backend
# 8000 for Chainlit frontend
EXPOSE 8001 8000

# Create a non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8001/api/v1/health || exit 1

# Default command (can be overridden in docker-compose)
# Start both FastAPI backend and Chainlit frontend using supervisord
CMD ["sh", "-c", "gunicorn app.main:app --bind 0.0.0.0:8001 --workers 2 --timeout 120 --worker-class uvicorn.workers.UvicornWorker & chainlit run frontend/chainlit_app.py --host 0.0.0.0 --port 8000"]
