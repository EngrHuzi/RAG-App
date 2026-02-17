"""Pytest configuration and fixtures."""
import asyncio
from typing import AsyncGenerator

import pytest
from httpx import AsyncClient

from app.core.embeddings import get_embedding_model
from app.core.llm import get_llm
from app.db.session import engine, async_session_maker
from app.main import app


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session():
    """Create test database session."""
    async with engine.begin() as conn:
        # Reset database
        await conn.run_sync(lambda conn: conn.execute("DROP SCHEMA public CASCADE"))
        await conn.run_sync(lambda conn: conn.execute("CREATE SCHEMA public"))
        await conn.run_sync(lambda conn: conn.execute("CREATE TABLE documents (id UUID PRIMARY KEY)"))

    async with async_session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create async HTTP client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def embedding_model():
    """Get embedding model."""
    return get_embedding_model()


@pytest.fixture
def llm():
    """Get LLM."""
    return get_llm()


# Test data
@pytest.fixture
def sample_pdf_content():
    """Sample PDF content."""
    return b"%PDF-1.4\nTest PDF content"


@pytest.fixture
def sample_docx_content():
    """Sample DOCX content."""
    # Minimal DOCX structure
    return b"PK\x03\x04"  # ZIP signature


@pytest.fixture
def sample_txt_content():
    """Sample TXT content."""
    return b"This is a test document.\nIt contains multiple lines.\nFor testing purposes."
