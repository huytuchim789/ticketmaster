from dataclasses import dataclass
from uuid import UUID

from application.exceptions import NotFoundError
from domain.entities import Venue
from domain.interfaces.repositories.venue_repository import VenueRepository


class VenueNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Venue not found")


@dataclass
class ListVenues:
    def execute(self, repo: VenueRepository, search: str) -> tuple[list[Venue], int]:
        return repo.find_all(search=search)


@dataclass
class GetVenue:
    def execute(self, repo: VenueRepository, venue_id: UUID) -> Venue:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        return venue


@dataclass
class CreateVenue:
    def execute(
        self,
        repo: VenueRepository,
        name: str,
        address: str,
        city: str,
        capacity: int,
        state: str | None = None,
        seat_map: dict | None = None,
    ) -> Venue:
        venue = Venue(
            name=name,
            address=address,
            city=city,
            state=state,
            capacity=capacity,
            seat_map=seat_map,
        )
        return repo.save(venue)


@dataclass
class UpdateVenue:
    def execute(
        self,
        repo: VenueRepository,
        venue_id: UUID,
        name: str,
        address: str,
        city: str,
        capacity: int,
        state: str | None = None,
        seat_map: dict | None = None,
    ) -> Venue:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        venue.name = name
        venue.address = address
        venue.city = city
        venue.state = state
        venue.capacity = capacity
        venue.seat_map = seat_map
        return repo.save(venue)


@dataclass
class DeleteVenue:
    def execute(self, repo: VenueRepository, venue_id: UUID) -> None:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        repo.delete(venue)
