"""Rename qdrant_id to vector_id in document_chunks table.

Revision ID: 001_rename_qdrant_id_to_vector_id
Revises:
Create Date: 2025-02-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_rename_qdrant_id_to_vector_id'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename qdrant_id column to vector_id."""
    # Using op.alter_column with PostgreSQL dialect
    op.execute(
        'ALTER TABLE document_chunks RENAME COLUMN qdrant_id TO vector_id'
    )


def downgrade() -> None:
    """Rename vector_id column back to qdrant_id."""
    op.execute(
        'ALTER TABLE document_chunks RENAME COLUMN vector_id TO qdrant_id'
    )
