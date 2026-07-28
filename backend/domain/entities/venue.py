from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class Venue:
    id: UUID
    name: str
    address: str
    city: str
    state: str
    capacity: int
    seat_map: dict
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        name: str,
        address: str,
        city: str,
        state: str,
        capacity: int,
        seat_map: dict,
    ) -> "Venue":
        now = datetime.utcnow()
        return Venue(
            id=uuid4(),
            name=name,
            address=address,
            city=city,
            state=state,
            capacity=capacity,
            seat_map=seat_map,
            created_at=now,
            updated_at=now,
        )
