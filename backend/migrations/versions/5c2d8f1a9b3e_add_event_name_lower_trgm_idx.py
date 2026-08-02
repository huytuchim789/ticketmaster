"""add case-insensitive trgm index on events.name for fuzzy search

Revision ID: 5c2d8f1a9b3e
Revises: 91adbc406cc3
Create Date: 2026-08-02 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op


revision: str = "5c2d8f1a9b3e"
down_revision: Union[str, None] = "91adbc406cc3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Accelerates the case-insensitive fuzzy fallback: lower(query) <% lower(name)
    # (the ix_events_name_trgm index only helps the raw case-sensitive operator).
    op.execute(
        "CREATE INDEX ix_events_name_trgm_lower "
        "ON events USING GIN (lower(name) gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_events_name_trgm_lower")
