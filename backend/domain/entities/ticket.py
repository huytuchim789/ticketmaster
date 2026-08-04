from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

TICKET_AVAILABLE = "available"
TICKET_RESERVED = "reserved"
TICKET_SOLD = "sold"


@dataclass
class Ticket:
    event_id: UUID
    section: str
    row: str
    seat_number: str
    price: int
    status: str = TICKET_AVAILABLE
    expires_at: datetime | None = None
    booking_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
