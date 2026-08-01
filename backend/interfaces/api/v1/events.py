from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from application.use_cases.events import (
    CreateEvent,
    DeleteEvent,
    GetEvent,
    ListEvents,
    UpdateEvent,
)
from infrastructure.database.models import Event as EventModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from interfaces.api.deps import get_event_repo, get_performer_repo
from interfaces.schemas.generated import (
    Event,
    EventCreateRequest,
    EventListResponse,
    EventUpdateRequest,
    Performer,
    Venue,
)

router = APIRouter(prefix="/events", tags=["events"])


def _to_event_response(event: EventModel) -> Event:
    return Event(
        id=event.id,
        venueId=event.venue_id,
        name=event.name,
        description=event.description,
        startDate=event.start_date,
        endDate=event.end_date,
        status=event.status,
        venue=Venue(
            id=event.venue.id,
            name=event.venue.name,
            address=event.venue.address,
            city=event.venue.city,
            state=event.venue.state,
            capacity=event.venue.capacity,
        ),
        performers=[
            Performer(
                id=p.id,
                name=p.name,
                genre=p.genre,
                description=p.description,
            )
            for p in event.performers
        ],
    )


@router.get("", response_model=EventListResponse)
def list_events(
    search: str = "",
    genre: str = "",
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=12, ge=1, le=100),
    repo: EventRepository = Depends(get_event_repo),
) -> EventListResponse:
    items, total = ListEvents().execute(repo, search, genre, from_date, to_date, page, limit)
    return EventListResponse(
        items=[_to_event_response(e) for e in items],
        total=total,
        page=page,
        limit=limit,
        hasMore=total > page * limit,
    )


@router.post("", response_model=Event, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreateRequest,
    event_repo: EventRepository = Depends(get_event_repo),
    performer_repo: PerformerRepository = Depends(get_performer_repo),
) -> Event:
    event = CreateEvent().execute(event_repo, performer_repo, body)
    return _to_event_response(event)


@router.get("/{event_id}", response_model=Event)
def get_event(
    event_id: UUID,
    repo: EventRepository = Depends(get_event_repo),
) -> Event:
    return _to_event_response(GetEvent().execute(repo, event_id))


@router.put("/{event_id}", response_model=Event)
def update_event(
    event_id: UUID,
    body: EventUpdateRequest,
    event_repo: EventRepository = Depends(get_event_repo),
    performer_repo: PerformerRepository = Depends(get_performer_repo),
) -> Event:
    event = UpdateEvent().execute(event_repo, performer_repo, event_id, body)
    return _to_event_response(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    repo: EventRepository = Depends(get_event_repo),
) -> None:
    DeleteEvent().execute(repo, event_id)
