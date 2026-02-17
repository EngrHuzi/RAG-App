"""Input validation helpers."""
import hashlib
import os
from pathlib import Path
from typing import Literal

from app.config import get_settings
from app.utils.exceptions import ValidationError

settings = get_settings()


def validate_file_extension(filename: str) -> Literal[True]:
    """
    Validate file extension against allowed extensions.

    Args:
        filename: Name of the file to validate

    Returns:
        True if valid

    Raises:
        ValidationError: If file extension is not allowed
    """
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        raise ValidationError(
            f"File type '{ext}' not allowed. Allowed types: {settings.allowed_extensions}"
        )
    return True


def validate_file_size(file_size: int) -> Literal[True]:
    """
    Validate file size against maximum allowed size.

    Args:
        file_size: Size of the file in bytes

    Returns:
        True if valid

    Raises:
        ValidationError: If file size exceeds maximum
    """
    if file_size > settings.max_upload_size:
        max_mb = settings.max_upload_size / (1024 * 1024)
        raise ValidationError(
            f"File size ({file_size / (1024 * 1024):.2f}MB) exceeds maximum allowed size ({max_mb:.0f}MB)"
        )
    return True


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal attacks.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove any path components
    filename = os.path.basename(filename)

    # Remove dangerous characters
    filename = "".join(c for c in filename if c.isalnum() or c in "._-")

    # Ensure filename is not empty
    if not filename:
        filename = "unnamed_file"

    return filename


def compute_content_hash(content: bytes) -> str:
    """
    Compute SHA-256 hash of content.

    Args:
        content: Content to hash

    Returns:
        Hexadecimal hash string
    """
    return hashlib.sha256(content).hexdigest()


def validate_query(query: str) -> Literal[True]:
    """
    Validate query string.

    Args:
        query: Query string to validate

    Returns:
        True if valid

    Raises:
        ValidationError: If query is invalid
    """
    query = query.strip()
    if not query:
        raise ValidationError("Query cannot be empty")
    if len(query) > 2000:
        raise ValidationError("Query is too long (max 2000 characters)")
    return True


def validate_document_id(document_id: str) -> Literal[True]:
    """
    Validate document ID format.

    Args:
        document_id: Document ID to validate

    Returns:
        True if valid

    Raises:
        ValidationError: If document ID is invalid
    """
    if not document_id or not isinstance(document_id, str):
        raise ValidationError("Invalid document ID")
    if len(document_id) > 100:
        raise ValidationError("Document ID is too long")
    return True
