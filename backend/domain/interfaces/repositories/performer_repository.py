from typing import Protocol

from domain.entities import Performer


class PerformerRepository(Protocol):
    """Port for performer persistence. Implemented by
    ``infrastructure.database.repository.performer_repository``.
    """

    def find_all(self, search: str = "", genre: str = "") -> tuple[list[Performer], int]: ...

    def find_by_id(self, performer_id: str) -> Performer | None: ...

    def save(self, performer: Performer) -> Performer: ...

    def delete(self, performer: Performer) -> None: ...
