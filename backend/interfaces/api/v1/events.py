from collections.abc import AsyncIterator
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from application.services.event_cache import EventCache
from application.use_cases.events import (
    CreateEvent,
    DeleteEvent,
    GetEvent,
    ListEvents,
    UpdateEvent,
)
from application.use_cases.tickets import ListTickets
from infrastructure.database.models import Event as EventModel
from infrastructure.database.models import Ticket as TicketModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.repository.venue_repository import VenueRepository
from infrastructure.events.sse import format_event, stream_channel
from interfaces.api.deps import (
    get_event_cache,
    get_event_repo,
    get_performer_repo,
    get_ticket_repo,
    get_venue_repo,
)
from interfaces.schemas.generated import (
    Event,
    EventCreateRequest,
    EventListResponse,
    EventUpdateRequest,
    Performer,
    Ticket,
    TicketListResponse,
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


def _to_ticket_response(ticket: TicketModel) -> Ticket:
    return Ticket(
        id=ticket.id,
        eventId=ticket.event_id,
        section=ticket.section,
        row=ticket.row,
        seatNumber=ticket.seat_number,
        price=ticket.price,
        status=ticket.status,
    )


@router.get("", response_model=EventListResponse)
def list_events(
    response: Response,
    search: str = "",
    genre: str = "",
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=12, ge=1, le=100),
    repo: EventRepository = Depends(get_event_repo),
    cache: EventCache = Depends(get_event_cache),
) -> EventListResponse:
    if search or genre or from_date or to_date:
        items, total = ListEvents().execute(repo, search, genre, from_date, to_date, page, limit)
        return EventListResponse(
            items=[_to_event_response(e) for e in items],
            total=total,
            page=page,
            limit=limit,
            hasMore=total > page * limit,
        )

    def rebuild() -> EventListResponse:
        items, total = ListEvents().execute(repo, "", "", None, None, page, limit)
        return EventListResponse(
            items=[_to_event_response(e) for e in items],
            total=total,
            page=page,
            limit=limit,
            hasMore=total > page * limit,
        )

    result = cache.get_list_or_rebuild(page, limit, EventListResponse, rebuild)
    response.headers["Cache-Control"] = "public, max-age=60"
    return result


@router.get("/{event_id}/tickets", response_model=TicketListResponse)
def list_event_tickets(
    response: Response,
    event_id: UUID,
    section: str | None = Query(default=None),
    event_repo: EventRepository = Depends(get_event_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
) -> TicketListResponse:
    items, total = ListTickets().execute(ticket_repo, event_repo, event_id, section)
    response.headers["Cache-Control"] = "public, max-age=30"
    return TicketListResponse(items=[_to_ticket_response(t) for t in items], total=total)


@router.get("/{event_id}/tickets/stream")
async def stream_event_tickets(
    event_id: UUID,
    event_repo: EventRepository = Depends(get_event_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
) -> StreamingResponse:
    items, _ = await run_in_threadpool(
        ListTickets().execute, ticket_repo, event_repo, event_id, None
    )
    snapshot = [_to_ticket_response(t) for t in items]
    channel = f"seats:{event_id}"

    def _seat_event(raw: str) -> str:
        ticket_id, status = raw.split(":", 1)
        return format_event("seat_changed", {"ticketId": ticket_id, "status": status})

    async def event_source() -> AsyncIterator[str]:
        yield format_event(
            "snapshot",
            {
                "eventId": str(event_id),
                "items": [t.model_dump(mode="json") for t in snapshot],
            },
        )
        async for chunk in stream_channel(channel, _seat_event):
            yield chunk

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("", response_model=Event, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreateRequest,
    event_repo: EventRepository = Depends(get_event_repo),
    performer_repo: PerformerRepository = Depends(get_performer_repo),
    venue_repo: VenueRepository = Depends(get_venue_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    cache: EventCache = Depends(get_event_cache),
) -> Event:
    event = CreateEvent().execute(event_repo, performer_repo, venue_repo, ticket_repo, body)
    cache.bump_list()
    return _to_event_response(event)


@router.get("/{event_id}", response_model=Event)
def get_event(
    response: Response,
    event_id: UUID,
    repo: EventRepository = Depends(get_event_repo),
    cache: EventCache = Depends(get_event_cache),
) -> Event:
    result = cache.get_event_or_rebuild(
        str(event_id),
        Event,
        lambda: _to_event_response(GetEvent().execute(repo, event_id)),
    )
    response.headers["Cache-Control"] = "public, max-age=300"
    return result


@router.put("/{event_id}", response_model=Event)
def update_event(
    event_id: UUID,
    body: EventUpdateRequest,
    event_repo: EventRepository = Depends(get_event_repo),
    performer_repo: PerformerRepository = Depends(get_performer_repo),
    cache: EventCache = Depends(get_event_cache),
) -> Event:
    event = UpdateEvent().execute(event_repo, performer_repo, event_id, body)
    cache.invalidate_event(str(event_id))
    cache.bump_list()
    return _to_event_response(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    repo: EventRepository = Depends(get_event_repo),
    cache: EventCache = Depends(get_event_cache),
) -> None:
    DeleteEvent().execute(repo, event_id)
    cache.invalidate_event(str(event_id))
    cache.bump_list()
