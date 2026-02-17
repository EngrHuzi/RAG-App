"""Health check endpoints."""
from datetime import UTC, datetime

from fastapi import APIRouter, status

from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check() -> dict[str, str | dict[str, str]]:
    """
    Comprehensive health check endpoint.

    Returns:
        Health status with timestamp and system information.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(UTC).isoformat(),
        "version": "0.1.0",
        "environment": settings.app_env,
        "system": {
            "llm_model": settings.llm_model,
            "embedding_model": settings.embedding_model,
            "vector_store": "chroma",
        },
    }


@router.get("/health/ready", status_code=status.HTTP_200_OK)
async def readiness_check() -> dict[str, str]:
    """
    Readiness check for Kubernetes/Railway.

    Returns:
        Readiness status.
    """
    # In a real application, check database and Chroma connectivity here
    return {"status": "ready"}


@router.get("/health/live", status_code=status.HTTP_200_OK)
async def liveness_check() -> dict[str, str]:
    """
    Liveness check for Kubernetes/Railway.

    Returns:
        Liveness status.
    """
    return {"status": "alive"}
