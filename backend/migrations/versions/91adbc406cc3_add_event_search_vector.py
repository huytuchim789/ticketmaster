"""add tsvector search column + gin index on events

Revision ID: 91adbc406cc3
Revises: 4bae57775bac
Create Date: 2026-08-01 22:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "91adbc406cc3"
down_revision: Union[str, None] = "4bae57775bac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_REFRESH_TERMS_SQL = """
UPDATE events
SET terms = to_tsvector(
    'simple',
    regexp_replace(lower(coalesce(name, '')), '[^a-z0-9 ]', '', 'g') || ' ' ||
    regexp_replace(lower(coalesce(description, '')), '[^a-z0-9 ]', '', 'g') || ' ' ||
    coalesce((
      SELECT string_agg(DISTINCT regexp_replace(lower(p.name), '[^a-z0-9 ]', '', 'g'), ' ')
      FROM event_performers ep
      JOIN performers p ON p.id = ep.performer_id
      WHERE ep.event_id = events.id
    ), '')
)
"""


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    op.add_column("events", sa.Column("terms", postgresql.TSVECTOR(), nullable=True))
    op.create_index("ix_events_terms_gin", "events", ["terms"], postgresql_using="gin")
    # GIN index with pg_trgm operator class to accelerate fuzzy substring/similarity
    # searches (e.g. searching "mtp" to match "M-TP").
    op.create_index(
        "ix_events_name_trgm", "events", ["name"], postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )

    # Populate the search vector for existing rows.
    op.execute(_REFRESH_TERMS_SQL)

    # Keep the vector in sync on event insert/update.
    op.execute(
        """
        CREATE FUNCTION events_refresh_terms() RETURNS TRIGGER AS $$
        BEGIN
          NEW.terms := to_tsvector(
            'simple',
            regexp_replace(lower(coalesce(NEW.name, '')), '[^a-z0-9 ]', '', 'g') || ' ' ||
            regexp_replace(lower(coalesce(NEW.description, '')), '[^a-z0-9 ]', '', 'g') || ' ' ||
            coalesce((
              SELECT string_agg(DISTINCT regexp_replace(lower(p.name), '[^a-z0-9 ]', '', 'g'), ' ')
              FROM event_performers ep
              JOIN performers p ON p.id = ep.performer_id
              WHERE ep.event_id = NEW.id
            ), '')
          );
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER events_terms_trigger
        BEFORE INSERT OR UPDATE OF name, description
        ON events FOR EACH ROW
        EXECUTE FUNCTION events_refresh_terms();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS events_terms_trigger ON events;")
    op.execute("DROP FUNCTION IF EXISTS events_refresh_terms();")
    op.drop_index("ix_events_name_trgm", table_name="events")
    op.drop_index("ix_events_terms_gin", table_name="events")
    op.drop_column("events", "terms")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm;")
