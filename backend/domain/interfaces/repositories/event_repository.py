from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from infrastructure.database.models import Event as EventModel
    from infrastructure.database.models import Performer as PerformerModel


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
    ) -> tuple[list[EventModel], int]: ...

    def find_by_id(self, event_id: str) -> EventModel | None: ...

    def save(self, event: EventModel) -> EventModel: ...

    def add_and_flush(self, event: EventModel) -> None: ...

    def replace_performers(
        self, event: EventModel, performers: list[PerformerModel]
    ) -> EventModel: ...

    def delete(self, event: EventModel) -> None: ...
