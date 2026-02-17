"""Application configuration using Pydantic Settings."""
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: Literal["development", "production", "testing"] = Field(
        default="development", description="Application environment"
    )
    app_name: str = Field(default="RAG Application", description="Application name")
    debug: bool = Field(default=False, description="Debug mode")
    allowed_origins: list[str] | str = Field(
        default=["http://localhost:8000", "http://localhost:8001"],
        description="CORS allowed origins",
    )
    max_upload_size: int = Field(default=10485760, description="Max upload size in bytes (10MB)")

    # Server
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8001, description="API port")
    workers: int = Field(default=4, description="Number of worker processes")

    # Embeddings (Local HuggingFace)
    embedding_model: str = Field(
        default="intfloat/e5-small-v2",
        description="Embedding model name",
    )
    model_cache_dir: str = Field(
        default="./data/models",
        description="Model cache directory",
    )

    # Google AI
    google_api_key: str | None = Field(
        default=None,
        description="Google AI API key for Gemini models",
    )

    # LLM (Gemini API)
    llm_model: str = Field(
        default="models/gemini-2.5-flash",
        description="LLM model name",
    )

    # Vector Database (Chroma)
    chroma_persist_directory: str = Field(
        default="./data/chroma_db",
        description="Directory for Chroma persistent storage",
    )
    chroma_collection_name: str = Field(
        default="documents",
        description="Chroma collection name",
    )
    vector_dimension: int = Field(
        default=384,
        description="Embedding vector dimension",
    )

    # Database (PostgreSQL)
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/rag_app",
        description="Database connection URL",
    )
    database_pool_size: int = Field(default=20, description="Database connection pool size")
    database_max_overflow: int = Field(default=10, description="Database max overflow")

    # RAG Configuration
    chunk_size: int = Field(default=512, description="Text chunk size for indexing")
    chunk_overlap: int = Field(default=50, description="Text chunk overlap")
    top_k: int = Field(default=5, description="Number of chunks to retrieve")
    streaming: bool = Field(default=True, description="Enable streaming responses")

    # Document Processing
    allowed_extensions: list[str] | str = Field(
        default=[".pdf", ".docx", ".txt"],
        description="Allowed file extensions",
    )

    # Storage
    documents_dir: str = Field(
        default="./data/documents",
        description="Directory to store uploaded documents",
    )

    # Monitoring
    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    log_level: str = Field(default="INFO", description="Logging level")

    @model_validator(mode="before")
    @classmethod
    def parse_allowed_lists(cls, data: dict) -> dict:
        """Parse allowed_origins and allowed_extensions from comma-separated strings."""
        if isinstance(data, dict):
            # Handle allowed_origins
            allowed_origins = data.get("allowed_origins")
            if isinstance(allowed_origins, str) and allowed_origins:
                data["allowed_origins"] = [
                    origin.strip() for origin in allowed_origins.split(",") if origin.strip()
                ]
            elif not allowed_origins:
                data["allowed_origins"] = ["http://localhost:8000", "http://localhost:8001"]

            # Handle allowed_extensions
            allowed_extensions = data.get("allowed_extensions")
            if isinstance(allowed_extensions, str) and allowed_extensions:
                data["allowed_extensions"] = [
                    ext.strip() for ext in allowed_extensions.split(",") if ext.strip()
                ]
            elif not allowed_extensions:
                data["allowed_extensions"] = [".pdf", ".docx", ".txt"]
        return data

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
