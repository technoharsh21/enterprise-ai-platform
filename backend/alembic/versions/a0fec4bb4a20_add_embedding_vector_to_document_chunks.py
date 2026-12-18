
"""add embedding vector to document chunks

Revision ID: a0fec4bb4a20
Revises: c3726f1bef88
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector


revision: str = "a0fec4bb4a20"
down_revision: Union[str, Sequence[str], None] = "c3726f1bef88"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document_chunks",
        sa.Column(
            "embedding",
            Vector(384),
            nullable=True
        )
    )


def downgrade() -> None:
    op.drop_column("document_chunks", "embedding")
