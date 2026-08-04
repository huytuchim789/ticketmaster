from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from application.exceptions import ConflictError, NotFoundError
from domain.entities import Event, Performer
from domain.interfaces.repositories.event_repository import EventRepository
from domain.interfaces.repositories.performer_repository import PerformerRepository
from domain.interfaces.repositories.ticket_repository import TicketRepository
from domain.interfaces.repositories.venue_repository import VenueRepository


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
    ) -> tuple[list[Event], int]:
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
    def execute(self, repo: EventRepository, event_id: UUID) -> Event:
        event = repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        return event


def _resolve_performers(repo: PerformerRepository, performer_ids: list[UUID]) -> list[Performer]:
    performers: list[Performer] = []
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
        venue_id: UUID,
        name: str,
        description: str,
        start_date: datetime,
        end_date: datetime,
        status: str,
        performer_ids: list[UUID],
    ) -> Event:
        performers = _resolve_performers(performer_repo, performer_ids)
        venue = venue_repo.find_by_id(str(venue_id))
        if venue is None:
            raise EventConflictError(f"Venue {venue_id} not found")
        event = Event(
            venue_id=venue_id,
            name=name,
            description=description,
            start_date=start_date,
            end_date=end_date,
            status=status,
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
        venue_id: UUID,
        name: str,
        description: str,
        start_date: datetime,
        end_date: datetime,
        status: str,
        performer_ids: list[UUID],
    ) -> Event:
        event = event_repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        performers = _resolve_performers(performer_repo, performer_ids)
        event.venue_id = venue_id
        event.name = name
        event.description = description
        event.start_date = start_date
        event.end_date = end_date
        event.status = status
        event.performers = performers
        return event_repo.save(event)


@dataclass
class DeleteEvent:
    def execute(self, repo: EventRepository, event_id: UUID) -> None:
        event = repo.find_by_id(str(event_id))
        if event is None:
            raise EventNotFoundError()
        repo.delete(event)
