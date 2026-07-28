from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import List
from uuid import UUID, uuid4


class BookingStatus:
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass
class Booking:
    id: UUID
    user_id: UUID
    ticket_ids: List[UUID]
    total_price: Decimal
    status: str
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        user_id: UUID,
        ticket_ids: List[UUID],
        total_price: Decimal,
    ) -> "Booking":
        now = datetime.utcnow()
        return Booking(
            id=uuid4(),
            user_id=user_id,
            ticket_ids=ticket_ids,
            total_price=total_price,
            status=BookingStatus.PENDING,
            created_at=now,
            updated_at=now,
        )

    def confirm(self) -> None:
        self.status = BookingStatus.CONFIRMED
        self.updated_at = datetime.utcnow()

    def cancel(self) -> None:
        self.status = BookingStatus.CANCELLED
        self.updated_at = datetime.utcnow()
