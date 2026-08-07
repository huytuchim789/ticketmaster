from typing import Protocol

from domain.entities import User


class UserRepository(Protocol):
    """Port for user persistence. Implemented by
    ``infrastructure.database.repository.user_repository``.
    """

    def find_by_email(self, email: str) -> User | None: ...

    def find_by_id(self, user_id: str) -> User | None: ...

    def save(self, user: User) -> User: ...
