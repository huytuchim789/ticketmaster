from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class Performer:
    id: UUID
    name: str
    description: str
    genre: str
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        name: str,
        description: str,
        genre: str,
    ) -> "Performer":
        now = datetime.utcnow()
        return Performer(
            id=uuid4(),
            name=name,
            description=description,
            genre=genre,
            created_at=now,
            updated_at=now,
        )
