from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass
class Event:
    id: UUID
    venue_id: UUID
    name: str
    description: str
    start_date: datetime
    end_date: datetime
    status: str
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        venue_id: UUID,
        name: str,
        description: str,
        start_date: datetime,
        end_date: datetime,
    ) -> "Event":
        now = datetime.utcnow()
        return Event(
            id=uuid4(),
            venue_id=venue_id,
            name=name,
            description=description,
            start_date=start_date,
            end_date=end_date,
            status="active",
            created_at=now,
            updated_at=now,
        )
