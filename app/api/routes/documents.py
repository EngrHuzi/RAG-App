"""Document management API endpoints."""
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.params import Form
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.documents import (
    ChunkResponse,
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from app.config import get_settings
from app.core.document_processor import document_processor
from app.core.rag_engine import rag_engine
from app.core.vector_store import delete_points
from app.db.models import Document, DocumentChunk
from app.db.repositories import DocumentChunkRepository, DocumentRepository
from app.db.session import get_db, get_db_context
from app.utils.exceptions import (
    DatabaseError,
    DocumentProcessingError,
    FileUploadError,
    VectorStoreError,
)
from app.utils.logging import get_logger
from app.utils.validators import (
    compute_content_hash,
    sanitize_filename,
    validate_file_extension,
    validate_file_size,
)

router = APIRouter(prefix="/documents", tags=["documents"])
settings = get_settings()
logger = get_logger(__name__)


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: Annotated[UploadFile, File(description="Document file (PDF, DOCX, TXT)")],
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> DocumentUploadResponse:
    """
    Upload and index a document.

    Supported formats: PDF, DOCX, TXT
    Maximum file size: 10MB
    """
    if db is None:
        async with get_db_context() as session:
            return await _upload_document(file, session)
    return await _upload_document(file, db)


async def _upload_document(file: UploadFile, db: AsyncSession) -> DocumentUploadResponse:
    """Internal upload logic."""
    try:
        # Validate file
        validate_file_extension(file.filename or "")
        content = await file.read()
        validate_file_size(len(content))

        # Compute content hash
        content_hash = compute_content_hash(content)

        # Check for duplicates
        doc_repo = DocumentRepository(db)
        existing = await doc_repo.get_by_content_hash(content_hash)
        if existing:
            logger.info(f"Duplicate document detected: {file.filename}")
            return DocumentUploadResponse(
                id=str(existing.id),
                filename=existing.filename,
                file_type=existing.file_type,
                file_size=existing.file_size,
                chunk_count=existing.chunk_count,
                status="duplicate",
                created_at=existing.created_at,
            )

        # Sanitize filename
        safe_filename = sanitize_filename(file.filename or "unnamed")
        file_ext = Path(safe_filename).suffix.lower()

        # Save file
        os.makedirs(settings.documents_dir, exist_ok=True)
        file_path = os.path.join(settings.documents_dir, f"{content_hash}{file_ext}")
        with open(file_path, "wb") as f:
            f.write(content)

        # Parse document
        parsed = await document_processor.parse(content, file_ext)

        # Create document record
        document = Document(
            id=str(uuid.uuid4()),
            filename=safe_filename,
            content_hash=content_hash,
            file_path=file_path,
            file_size=len(content),
            file_type=file_ext,
            title=parsed["metadata"].get("title"),
            author=parsed["metadata"].get("author"),
            subject=parsed["metadata"].get("subject"),
            page_count=parsed["page_count"],
            word_count=parsed["word_count"],
        )
        document = await doc_repo.create(document)

        # Create chunks
        nodes = await document_processor.create_llama_documents(
            parsed["text"],
            {"filename": safe_filename, **parsed["metadata"]},
            str(document.id),
        )

        # Add to RAG engine
        await rag_engine.add_documents(nodes)

        # Create chunk records
        chunk_repo = DocumentChunkRepository(db)
        chunks = [
            DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=str(document.id),
                chunk_index=i,
                vector_id=node.node_id,
                content=node.text,
                metadata=node.metadata,
            )
            for i, node in enumerate(nodes)
        ]
        await chunk_repo.bulk_create(chunks)

        # Update chunk count
        document.chunk_count = len(chunks)
        await doc_repo.update(str(document.id), {"chunk_count": len(chunks)})

        logger.info(f"Document uploaded successfully: {safe_filename} ({len(chunks)} chunks)")

        return DocumentUploadResponse(
            id=str(document.id),
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            chunk_count=document.chunk_count,
            status="success",
            created_at=document.created_at,
        )

    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except (DocumentProcessingError, VectorStoreError, DatabaseError) as e:
        logger.error(f"Failed to upload document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    file_type: str | None = None,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> DocumentListResponse:
    """
    List all documents with pagination.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        file_type: Optional file type filter
    """
    if db is None:
        async with get_db_context() as session:
            return await _list_documents(skip, limit, file_type, session)
    return await _list_documents(skip, limit, file_type, db)


async def _list_documents(
    skip: int,
    limit: int,
    file_type: str | None,
    db: AsyncSession,
) -> DocumentListResponse:
    """Internal list logic."""
    try:
        doc_repo = DocumentRepository(db)
        documents = await doc_repo.list_documents(skip, limit, file_type)
        total = await doc_repo.count()

        return DocumentListResponse(
            documents=[doc.to_dict() for doc in documents],
            total=total,
            page=skip // limit + 1,
            page_size=limit,
        )

    except DatabaseError as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> DocumentResponse:
    """Get document details by ID."""
    if db is None:
        async with get_db_context() as session:
            return await _get_document(document_id, session)
    return await _get_document(document_id, db)


async def _get_document(document_id: str, db: AsyncSession) -> DocumentResponse:
    """Internal get logic."""
    try:
        doc_repo = DocumentRepository(db)
        document = await doc_repo.get_by_id(document_id)

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        return document.to_dict()

    except HTTPException:
        raise
    except DatabaseError as e:
        logger.error(f"Failed to get document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> DocumentDeleteResponse:
    """
    Delete a document and all associated chunks.

    Args:
        document_id: Document UUID
    """
    if db is None:
        async with get_db_context() as session:
            return await _delete_document(document_id, session)
    return await _delete_document(document_id, db)


async def _delete_document(document_id: str, db: AsyncSession) -> DocumentDeleteResponse:
    """Internal delete logic."""
    try:
        doc_repo = DocumentRepository(db)
        chunk_repo = DocumentChunkRepository(db)

        # Check document exists
        document = await doc_repo.get_by_id(document_id)
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        # Get all chunks
        chunks = await chunk_repo.get_by_document_id(document_id)
        vector_ids = [chunk.vector_id for chunk in chunks]

        # Delete from Chroma
        if vector_ids:
            await delete_points(vector_ids)

        # Delete chunks from database
        await chunk_repo.delete_by_document_id(document_id)

        # Delete document from database
        await doc_repo.delete(document_id)

        # Delete file
        try:
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
        except Exception as e:
            logger.warning(f"Failed to delete file: {e}")

        logger.info(f"Document deleted: {document_id}")

        return DocumentDeleteResponse(
            id=document_id,
            status="deleted",
            message=f"Document {document.filename} deleted successfully",
        )

    except HTTPException:
        raise
    except (DatabaseError, VectorStoreError) as e:
        logger.error(f"Failed to delete document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/{document_id}/chunks", response_model=list[ChunkResponse])
async def get_document_chunks(
    document_id: str,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> list[ChunkResponse]:
    """Get all chunks for a document."""
    if db is None:
        async with get_db_context() as session:
            return await _get_document_chunks(document_id, session)
    return await _get_document_chunks(document_id, db)


async def _get_document_chunks(document_id: str, db: AsyncSession) -> list[ChunkResponse]:
    """Internal get chunks logic."""
    try:
        chunk_repo = DocumentChunkRepository(db)
        chunks = await chunk_repo.get_by_document_id(document_id)

        return [chunk.to_dict() for chunk in chunks]

    except DatabaseError as e:
        logger.error(f"Failed to get chunks: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
