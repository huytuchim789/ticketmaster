from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from domain.entities.event import Event
from domain.entities.ticket import Ticket

BOOKING_RESERVED = "reserved"
BOOKING_CONFIRMED = "confirmed"
BOOKING_CANCELLED = "cancelled"
BOOKING_EXPIRED = "expired"

PAYMENT_UNPAID = "unpaid"
PAYMENT_PAID = "paid"


@dataclass
class Booking:
    user_id: UUID
    event_id: UUID
    quantity: int
    total_price: int
    idempotency_key: str
    status: str = BOOKING_RESERVED
    payment_status: str = PAYMENT_UNPAID
    payment_ref: str | None = None
    payment_meta: dict | None = None
    expires_at: datetime | None = None
    confirmed_at: datetime | None = None
    cancelled_at: datetime | None = None
    paid_at: datetime | None = None
    seats: list[Ticket] = field(default_factory=list)
    event: Event | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
