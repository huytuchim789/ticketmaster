from uuid import UUID

from fastapi import APIRouter, Depends, status

from application.services.venue_service import (
    CreateVenue,
    DeleteVenue,
    GetVenue,
    ListVenues,
    UpdateVenue,
)
from domain.interfaces.repositories.venue_repository import VenueRepository
from infrastructure.database.models import Venue as VenueModel
from interfaces.api.deps import get_venue_repo
from interfaces.schemas.generated import (
    SeatMap,
    Venue,
    VenueCreateRequest,
    VenueListResponse,
    VenueUpdateRequest,
)

router = APIRouter(prefix="/venues", tags=["venues"])


def _to_venue_response(venue: VenueModel) -> Venue:
    return Venue(
        id=venue.id,
        name=venue.name,
        address=venue.address,
        city=venue.city,
        state=venue.state,
        capacity=venue.capacity,
        seatMap=SeatMap(**venue.seat_map) if venue.seat_map else None,
    )


@router.get("", response_model=VenueListResponse)
def list_venues(
    search: str = "",
    repo: VenueRepository = Depends(get_venue_repo),
) -> VenueListResponse:
    items, total = ListVenues().execute(repo, search)
    return VenueListResponse(items=[_to_venue_response(v) for v in items], total=total)


@router.post("", response_model=Venue, status_code=status.HTTP_201_CREATED)
def create_venue(
    body: VenueCreateRequest,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return _to_venue_response(CreateVenue().execute(repo, body))


@router.get("/{venue_id}", response_model=Venue)
def get_venue(
    venue_id: UUID,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return _to_venue_response(GetVenue().execute(repo, venue_id))


@router.put("/{venue_id}", response_model=Venue)
def update_venue(
    venue_id: UUID,
    body: VenueUpdateRequest,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return _to_venue_response(UpdateVenue().execute(repo, venue_id, body))


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_venue(
    venue_id: UUID,
    repo: VenueRepository = Depends(get_venue_repo),
) -> None:
    DeleteVenue().execute(repo, venue_id)
