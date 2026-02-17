"""Custom exceptions for the RAG application."""


class RAGApplicationError(Exception):
    """Base exception for RAG application."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        """
        Initialize exception.

        Args:
            message: Error message
            details: Additional error details
        """
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DocumentProcessingError(RAGApplicationError):
    """Exception raised when document processing fails."""

    pass


class EmbeddingGenerationError(RAGApplicationError):
    """Exception raised when embedding generation fails."""

    pass


class VectorStoreError(RAGApplicationError):
    """Exception raised when vector store operations fail."""

    pass


class LLMError(RAGApplicationError):
    """Exception raised when LLM operations fail."""

    pass


class DatabaseError(RAGApplicationError):
    """Exception raised when database operations fail."""

    pass


class ValidationError(RAGApplicationError):
    """Exception raised when input validation fails."""

    pass


class FileUploadError(RAGApplicationError):
    """Exception raised when file upload fails."""

    pass


class ConfigurationError(RAGApplicationError):
    """Exception raised when configuration is invalid."""

    pass
