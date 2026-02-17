"""Common API schemas."""
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    timestamp: str
    version: str
    environment: str


class ErrorResponse(BaseModel):
    """Error response schema."""

    detail: str
    errors: dict | None = None


class MessageResponse(BaseModel):
    """Generic message response."""

    message: str
