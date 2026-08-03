from dataclasses import dataclass
from datetime import date
from uuid import UUID

from application.exceptions import ConflictError, NotFoundError
from infrastructure.database.models import Event as EventModel
from infrastructure.database.models import Performer as PerformerModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.performer_repository import PerformerRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.repository.venue_repository import VenueRepository
from interfaces.schemas.generated import EventCreateRequest, EventUpdateRequest


class EventNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Event not found")


class EventConflictError(ConflictError):
    def __init__(self, message: str) -> None:
        super().__init__(message)


@dataclass
class ListEvents:
    def execute(
        self,
        repo: EventRepository,
        search: str,
        genre: str,
        from_date: date | None,
        to_date: date | None,
        page: int,
        limit: int,
    ) -> tuple[list[EventModel], int]:
        return repo.find_all(
            search=search,
            genre=genre,
            from_date=from_date,
            to_date=to_date,
            page=page,
            limit=limit,
        )


@dataclass
class GetEvent:
    def execute(self, repo: EventRepository, event_id: UUID) -> EventModel:
        event = repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        return event


def _resolve_performers(
    repo: PerformerRepository, performer_ids: list[UUID]
) -> list[PerformerModel]:
    performers: list[PerformerModel] = []
    for performer_id in performer_ids:
        performer = repo.find_by_id(str(performer_id))
        if performer is None:
            raise EventConflictError(f"Performer {performer_id} not found")
        performers.append(performer)
    return performers


@dataclass
class CreateEvent:
    def execute(
        self,
        event_repo: EventRepository,
        performer_repo: PerformerRepository,
        venue_repo: VenueRepository,
        ticket_repo: TicketRepository,
        body: EventCreateRequest,
    ) -> EventModel:
        performers = _resolve_performers(performer_repo, body.performerIds)
        venue = venue_repo.find_by_id(str(body.venueId))
        if venue is None:
            raise EventConflictError(f"Venue {body.venueId} not found")
        event = EventModel(
            venue_id=body.venueId,
            name=body.name,
            description=body.description,
            start_date=body.startDate,
            end_date=body.endDate,
            status=body.status.value if body.status is not None else "active",
            performers=performers,
        )
        # Flush first so event.id is populated (Python-side default) before
        # ticket rows reference it, then let save() commit everything together.
        event_repo.add_and_flush(event)
        ticket_repo.create_for_event(event.id, venue.seat_map or {})
        return event_repo.save(event)


@dataclass
class UpdateEvent:
    def execute(
        self,
        event_repo: EventRepository,
        performer_repo: PerformerRepository,
        event_id: UUID,
        body: EventUpdateRequest,
    ) -> EventModel:
        event = event_repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        performers = _resolve_performers(performer_repo, body.performerIds)
        event.venue_id = body.venueId
        event.name = body.name
        event.description = body.description
        event.start_date = body.startDate
        event.end_date = body.endDate
        event.status = body.status.value if body.status is not None else event.status
        return event_repo.replace_performers(event, performers)


@dataclass
class DeleteEvent:
    def execute(self, repo: EventRepository, event_id: UUID) -> None:
        event = repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        repo.delete(event)
