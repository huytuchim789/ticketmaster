from dataclasses import dataclass
from uuid import UUID

from application.exceptions import NotFoundError
from infrastructure.database.models import Venue as VenueModel
from infrastructure.database.repository.venue_repository import VenueRepository
from interfaces.schemas.generated import VenueCreateRequest, VenueUpdateRequest


class VenueNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Venue not found")


@dataclass
class ListVenues:
    def execute(self, repo: VenueRepository, search: str) -> tuple[list[VenueModel], int]:
        return repo.find_all(search=search)


@dataclass
class GetVenue:
    def execute(self, repo: VenueRepository, venue_id: UUID) -> VenueModel:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        return venue


@dataclass
class CreateVenue:
    def execute(self, repo: VenueRepository, body: VenueCreateRequest) -> VenueModel:
        venue = VenueModel(
            name=body.name,
            address=body.address,
            city=body.city,
            state=body.state,
            capacity=body.capacity,
            seat_map=body.seatMap.model_dump() if body.seatMap else None,
        )
        return repo.save(venue)


@dataclass
class UpdateVenue:
    def execute(
        self, repo: VenueRepository, venue_id: UUID, body: VenueUpdateRequest
    ) -> VenueModel:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        venue.name = body.name
        venue.address = body.address
        venue.city = body.city
        venue.state = body.state
        venue.capacity = body.capacity
        venue.seat_map = body.seatMap.model_dump() if body.seatMap else None
        return repo.save(venue)


@dataclass
class DeleteVenue:
    def execute(self, repo: VenueRepository, venue_id: UUID) -> None:
        venue = repo.find_by_id(str(venue_id))
        if venue is None:
            raise VenueNotFoundError()
        repo.delete(venue)
