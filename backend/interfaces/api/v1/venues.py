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
from interfaces.api.deps import get_venue_repo
from interfaces.api.mappers import to_venue_response
from interfaces.schemas.generated import (
    Venue,
    VenueCreateRequest,
    VenueListResponse,
    VenueUpdateRequest,
)

router = APIRouter(prefix="/venues", tags=["venues"])


@router.get("", response_model=VenueListResponse)
def list_venues(
    search: str = "",
    repo: VenueRepository = Depends(get_venue_repo),
) -> VenueListResponse:
    items, total = ListVenues().execute(repo, search)
    return VenueListResponse(items=[to_venue_response(v) for v in items], total=total)


@router.post("", response_model=Venue, status_code=status.HTTP_201_CREATED)
def create_venue(
    body: VenueCreateRequest,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return to_venue_response(
        CreateVenue().execute(
            repo,
            body.name,
            body.address,
            body.city,
            body.capacity,
            body.state,
            body.seatMap.model_dump() if body.seatMap else None,
        )
    )


@router.get("/{venue_id}", response_model=Venue)
def get_venue(
    venue_id: UUID,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return to_venue_response(GetVenue().execute(repo, venue_id))


@router.put("/{venue_id}", response_model=Venue)
def update_venue(
    venue_id: UUID,
    body: VenueUpdateRequest,
    repo: VenueRepository = Depends(get_venue_repo),
) -> Venue:
    return to_venue_response(
        UpdateVenue().execute(
            repo,
            venue_id,
            body.name,
            body.address,
            body.city,
            body.capacity,
            body.state,
            body.seatMap.model_dump() if body.seatMap else None,
        )
    )


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_venue(
    venue_id: UUID,
    repo: VenueRepository = Depends(get_venue_repo),
) -> None:
    DeleteVenue().execute(repo, venue_id)
