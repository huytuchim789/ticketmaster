from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from infrastructure.database.models import User as UserModel


class UserRepository(Protocol):
    """Port for user persistence. Implemented by
    ``infrastructure.database.repository.user_repository``.
    """

    def find_by_email(self, email: str) -> UserModel | None: ...

    def find_by_id(self, user_id: str) -> UserModel | None: ...

    def save(self, user: UserModel) -> UserModel: ...
