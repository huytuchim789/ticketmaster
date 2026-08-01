from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Index, String, Table, event, text
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from infrastructure.database.base import Base
from infrastructure.database.models.performer import Performer
from infrastructure.database.models.venue import Venue

event_performers = Table(
    "event_performers",
    Base.metadata,
    Column(
        "event_id",
        PGUUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "performer_id",
        PGUUID(as_uuid=True),
        ForeignKey("performers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    venue_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("venues.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    terms: Mapped[TSVECTOR] = mapped_column(TSVECTOR(), nullable=True)

    venue: Mapped[Venue] = relationship("Venue", lazy="joined")
    performers: Mapped[list[Performer]] = relationship(
        "Performer", secondary=event_performers, lazy="selectin", order_by="Performer.name"
    )

    __table_args__ = (Index("ix_events_terms_gin", "terms", postgresql_using="gin"),)


@event.listens_for(Session, "after_flush")
def _refresh_terms_on_flush(session: Session, flush_context: object) -> None:
    """Recompute event.tsvector search vectors after a flush.

    Running at the ``after_flush`` stage (rather than ``after_insert``) ensures
    that the ``event_performers`` junction rows have already been written, so the
    performer-name subquery in the refresh statement is correct.

    Hyphens and other non-alphanumeric separators are stripped so that tokens
    like "M-TP" are indexed as the single token "mtp" (otherwise PostgreSQL's
    ``simple`` text search would split them into "m" and "tp", breaking
    abbreviation lookups such as searching "mtp").
    """
    event_ids: list[UUID] = [
        obj.id for obj in session.dirty.union(session.new) if isinstance(obj, Event)
    ]
    if not event_ids:
        return
    session.execute(
        text(
            """
            UPDATE events
            SET terms = to_tsvector('simple',
                regexp_replace(lower(COALESCE(name, '')), '[^a-z0-9 ]', '', 'g') ||
                ' ' ||
                regexp_replace(lower(COALESCE(description, '')), '[^a-z0-9 ]', '', 'g') ||
                ' ' ||
                COALESCE((
                    SELECT string_agg(
                        DISTINCT regexp_replace(lower(p.name), '[^a-z0-9 ]', '', 'g'),
                        ' '
                    )
                    FROM event_performers ep
                    JOIN performers p ON p.id = ep.performer_id
                    WHERE ep.event_id = events.id
                ), '')
            )
            WHERE id = ANY(:ids)
            """
        ),
        {"ids": event_ids},
    )
