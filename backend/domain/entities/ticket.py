from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional
from uuid import UUID, uuid4

HOLD_DURATION_MINUTES = 10


class TicketStatus:
    AVAILABLE = "available"
    RESERVED = "reserved"
    BOOKED = "booked"


@dataclass
class Ticket:
    id: UUID
    event_id: UUID
    booking_id: Optional[UUID]
    section: str
    row: str
    seat_number: str
    price: Decimal
    status: str
    version: int
    hold_expires_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        event_id: UUID,
        section: str,
        row: str,
        seat_number: str,
        price: Decimal,
    ) -> "Ticket":
        now = datetime.utcnow()
        return Ticket(
            id=uuid4(),
            event_id=event_id,
            booking_id=None,
            section=section,
            row=row,
            seat_number=seat_number,
            price=price,
            status=TicketStatus.AVAILABLE,
            version=1,
            hold_expires_at=None,
            created_at=now,
            updated_at=now,
        )

    def is_available(self) -> bool:
        if self.status == TicketStatus.AVAILABLE:
            return True
        if (self.status == TicketStatus.RESERVED
                and self.hold_expires_at
                and self.hold_expires_at < datetime.utcnow()):
            return True
        return False

    def reserve(self) -> None:
        self.status = TicketStatus.RESERVED
        self.hold_expires_at = datetime.utcnow() + timedelta(minutes=HOLD_DURATION_MINUTES)
        self.version += 1
        self.updated_at = datetime.utcnow()

    def confirm_booking(self, booking_id: UUID) -> None:
        self.status = TicketStatus.BOOKED
        self.booking_id = booking_id
        self.hold_expires_at = None
        self.version += 1
        self.updated_at = datetime.utcnow()

    def release(self) -> None:
        self.status = TicketStatus.AVAILABLE
        self.booking_id = None
        self.hold_expires_at = None
        self.version += 1
        self.updated_at = datetime.utcnow()
