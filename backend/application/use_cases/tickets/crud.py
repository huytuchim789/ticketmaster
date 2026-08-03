from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from application.exceptions import NotFoundError
from infrastructure.database.models import Ticket as TicketModel
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.ticket_repository import TicketRepository


class EventNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Event not found")


@dataclass
class ListTickets:
    def execute(
        self,
        ticket_repo: TicketRepository,
        event_repo: EventRepository,
        event_id: UUID,
        section: str | None = None,
    ) -> tuple[list[TicketModel], int]:
        if event_repo.find_by_id(str(event_id)) is None:
            raise EventNotFoundError
        items = ticket_repo.find_by_event(event_id, section)
        return items, len(items)
