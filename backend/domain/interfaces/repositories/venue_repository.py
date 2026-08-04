from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from infrastructure.database.models import Venue as VenueModel


class VenueRepository(Protocol):
    """Port for venue persistence. Implemented by
    ``infrastructure.database.repository.venue_repository``.
    """

    def find_all(self, search: str = "") -> tuple[list[VenueModel], int]: ...

    def find_by_id(self, venue_id: str) -> VenueModel | None: ...

    def save(self, venue: VenueModel) -> VenueModel: ...

    def delete(self, venue: VenueModel) -> None: ...
