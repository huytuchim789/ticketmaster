from typing import Protocol

from domain.entities import Venue


class VenueRepository(Protocol):
    """Port for venue persistence. Implemented by
    ``infrastructure.database.repository.venue_repository``.
    """

    def find_all(self, search: str = "") -> tuple[list[Venue], int]: ...

    def find_by_id(self, venue_id: str) -> Venue | None: ...

    def save(self, venue: Venue) -> Venue: ...

    def delete(self, venue: Venue) -> None: ...
