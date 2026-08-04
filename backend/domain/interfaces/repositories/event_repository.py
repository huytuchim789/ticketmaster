from datetime import date
from typing import Protocol

from domain.entities import Event, Performer


class EventRepository(Protocol):
    """Port for event persistence. Implemented by
    ``infrastructure.database.repository.event_repository``.
    """

    def find_all(
        self,
        search: str = "",
        genre: str = "",
        from_date: date | None = None,
        to_date: date | None = None,
        status: str = "active",
        page: int = 1,
        limit: int = 12,
    ) -> tuple[list[Event], int]: ...

    def find_by_id(self, event_id: str) -> Event | None: ...

    def save(self, event: Event) -> Event: ...

    def add_and_flush(self, event: Event) -> None: ...

    def replace_performers(self, event: Event, performers: list[Performer]) -> Event: ...

    def delete(self, event: Event) -> None: ...
