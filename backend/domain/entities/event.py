from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from domain.entities.performer import Performer
from domain.entities.venue import Venue

EVENT_ACTIVE = "active"


@dataclass
class Event:
    venue_id: UUID
    name: str
    description: str
    start_date: datetime
    end_date: datetime
    status: str = EVENT_ACTIVE
    performers: list[Performer] = field(default_factory=list)
    venue: Venue | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
