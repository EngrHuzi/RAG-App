"""Document processing for PDF, DOCX, and TXT files."""
import re
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from llama_index.core import Document as LlamaDocument
from llama_index.core.node_parser import SentenceSplitter
from pypdf import PdfReader

from app.config import get_settings
from app.utils.exceptions import DocumentProcessingError
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class DocumentProcessor:
    """Process and parse various document formats."""

    def __init__(self) -> None:
        """Initialize document processor."""
        self.splitter = SentenceSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )

    async def parse_pdf(self, file_path: str | bytes) -> dict[str, Any]:
        """
        Parse PDF file and extract text and metadata.

        Args:
            file_path: Path to PDF file or bytes content

        Returns:
            Dictionary with text, metadata, and page count
        """
        try:
            if isinstance(file_path, bytes):
                file_path = BytesIO(file_path)

            reader = PdfReader(file_path)
            pages = []
            metadata = {}

            # Extract metadata
            if reader.metadata:
                metadata = {
                    "title": reader.metadata.get("/Title", ""),
                    "author": reader.metadata.get("/Author", ""),
                    "subject": reader.metadata.get("/Subject", ""),
                }

            # Extract text from all pages
            for page_num, page in enumerate(reader.pages, start=1):
                try:
                    text = page.extract_text()
                    if text.strip():
                        pages.append(
                            {
                                "page": page_num,
                                "text": text.strip(),
                            }
                        )
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {e}")

            if not pages:
                raise DocumentProcessingError("No text content found in PDF")

            # Combine all pages
            full_text = "\n\n".join([p["text"] for p in pages])

            # Count words
            word_count = len(re.findall(r"\b\w+\b", full_text))

            return {
                "text": full_text,
                "pages": pages,
                "page_count": len(pages),
                "word_count": word_count,
                "metadata": metadata,
            }

        except Exception as e:
            logger.error(f"Failed to parse PDF: {e}")
            raise DocumentProcessingError(f"Failed to parse PDF: {e}") from e

    async def parse_docx(self, file_path: str | bytes) -> dict[str, Any]:
        """
        Parse DOCX file and extract text and metadata.

        Args:
            file_path: Path to DOCX file or bytes content

        Returns:
            Dictionary with text and metadata
        """
        try:
            if isinstance(file_path, bytes):
                file_path = BytesIO(file_path)

            doc = DocxDocument(file_path)

            # Extract paragraphs
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(paragraphs)

            if not full_text:
                raise DocumentProcessingError("No text content found in DOCX")

            # Extract metadata
            metadata = {
                "title": doc.core_properties.title or "",
                "author": doc.core_properties.author or "",
                "subject": doc.core_properties.subject or "",
            }

            # Count words
            word_count = len(re.findall(r"\b\w+\b", full_text))

            return {
                "text": full_text,
                "page_count": None,  # DOCX doesn't have fixed pages
                "word_count": word_count,
                "metadata": metadata,
            }

        except Exception as e:
            logger.error(f"Failed to parse DOCX: {e}")
            raise DocumentProcessingError(f"Failed to parse DOCX: {e}") from e

    async def parse_txt(self, file_path: str | bytes) -> dict[str, Any]:
        """
        Parse TXT file and extract text.

        Args:
            file_path: Path to TXT file or bytes content

        Returns:
            Dictionary with text
        """
        try:
            if isinstance(file_path, bytes):
                text = file_path.decode("utf-8")
            else:
                with open(file_path, "r", encoding="utf-8") as f:
                    text = f.read()

            if not text.strip():
                raise DocumentProcessingError("No text content found in TXT")

            # Count words
            word_count = len(re.findall(r"\b\w+\b", text))

            return {
                "text": text.strip(),
                "page_count": None,
                "word_count": word_count,
                "metadata": {},
            }

        except UnicodeDecodeError:
            # Try with different encoding
            try:
                if isinstance(file_path, bytes):
                    text = file_path.decode("latin-1")
                else:
                    with open(file_path, "r", encoding="latin-1") as f:
                        text = f.read()

                word_count = len(re.findall(r"\b\w+\b", text))

                return {
                    "text": text.strip(),
                    "page_count": None,
                    "word_count": word_count,
                    "metadata": {},
                }
            except Exception as e:
                raise DocumentProcessingError(f"Failed to decode TXT file: {e}") from e

        except Exception as e:
            logger.error(f"Failed to parse TXT: {e}")
            raise DocumentProcessingError(f"Failed to parse TXT: {e}") from e

    async def parse(self, file_path: str | bytes, file_type: str) -> dict[str, Any]:
        """
        Parse document based on file type.

        Args:
            file_path: Path to file or bytes content
            file_type: File extension (e.g., '.pdf', '.docx', '.txt')

        Returns:
            Dictionary with text and metadata

        Raises:
            DocumentProcessingError: If file type is not supported
        """
        file_type = file_type.lower()

        if file_type == ".pdf":
            return await self.parse_pdf(file_path)
        elif file_type == ".docx":
            return await self.parse_docx(file_path)
        elif file_type == ".txt":
            return await self.parse_txt(file_path)
        else:
            raise DocumentProcessingError(f"Unsupported file type: {file_type}")

    async def create_llama_documents(
        self,
        text: str,
        metadata: dict[str, Any],
        document_id: str,
    ) -> list[LlamaDocument]:
        """
        Create LlamaIndex documents from text.

        Args:
            text: Full document text
            metadata: Document metadata
            document_id: Document UUID

        Returns:
            List of LlamaIndex Document objects
        """
        try:
            doc = LlamaDocument(
                text=text,
                metadata={
                    **metadata,
                    "document_id": document_id,
                },
            )

            # Split into chunks
            nodes = self.splitter.get_nodes_from_documents([doc])

            # Add metadata to each node
            for i, node in enumerate(nodes):
                node.metadata = {
                    **node.metadata,
                    "chunk_index": i,
                    "document_id": document_id,
                }

            return nodes

        except Exception as e:
            logger.error(f"Failed to create LlamaIndex documents: {e}")
            raise DocumentProcessingError(f"Failed to create documents: {e}") from e


# Singleton instance
document_processor = DocumentProcessor()
