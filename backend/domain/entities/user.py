from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class User:
    id: UUID
    email: str
    name: str
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(email: str, name: str) -> "User":
        now = datetime.utcnow()
        return User(
            id=uuid4(),
            email=email,
            name=name,
            created_at=now,
            updated_at=now,
        )
