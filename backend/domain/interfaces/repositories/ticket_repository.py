from datetime import datetime
from typing import Protocol
from uuid import UUID

from domain.entities import Ticket


class SeatUnavailableError(Exception):
    """Raised when a seat can no longer be reserved."""


class TicketRepository(Protocol):
    """Port for ticket persistence. Implemented by
    ``infrastructure.database.repository.ticket_repository``.
    """

    def find_by_event(self, event_id: UUID, section: str | None = None) -> list[Ticket]: ...

    def count_by_event(self, event_id: UUID, section: str | None = None) -> int: ...

    def find_by_ids(self, ticket_ids: list[UUID]) -> list[Ticket]: ...

    def create_for_event(self, event_id: UUID, seat_map: dict) -> list[Ticket]: ...

    def reserve(self, ticket_ids: list[UUID], booking_id: UUID, expires_at: datetime) -> None: ...

    def release(self, ticket_ids: list[UUID], booking_id: UUID) -> None: ...

    def mark_sold(self, ticket_ids: list[UUID], booking_id: UUID) -> int: ...

    def sweep_expired(self) -> int: ...

    def find_expired_reserved(self) -> list[tuple[UUID, UUID]]: ...
