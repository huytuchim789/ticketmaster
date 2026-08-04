from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import cast
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from domain.entities import Ticket
from domain.interfaces.repositories.ticket_repository import SeatUnavailableError
from infrastructure.database.mappers import ticket_to_domain
from infrastructure.database.models import Ticket as TicketModel
from infrastructure.database.models.ticket import (
    TICKET_AVAILABLE,
    TICKET_RESERVED,
    TICKET_SOLD,
)


@dataclass
class TicketRepository:
    db: Session

    def find_by_event(self, event_id: UUID, section: str | None = None) -> list[Ticket]:
        query = select(TicketModel).where(TicketModel.event_id == event_id)
        if section:
            query = query.where(TicketModel.section == section)
        query = query.order_by(TicketModel.section, TicketModel.row, TicketModel.seat_number)
        return [ticket_to_domain(t) for t in self.db.execute(query).scalars()]

    def count_by_event(self, event_id: UUID, section: str | None = None) -> int:
        query = select(func.count(TicketModel.id)).where(TicketModel.event_id == event_id)
        if section:
            query = query.where(TicketModel.section == section)
        return self.db.execute(query).scalar_one()

    def find_by_ids(self, ticket_ids: list[UUID]) -> list[Ticket]:
        query = select(TicketModel).where(TicketModel.id.in_(ticket_ids))
        return [ticket_to_domain(t) for t in self.db.execute(query).scalars()]

    def create_for_event(self, event_id: UUID, seat_map: dict) -> list[Ticket]:
        tickets: list[TicketModel] = []
        for section in seat_map.get("sections", []):
            for row in section.get("rows", []):
                for seat_number in range(1, int(row.get("seats", 0)) + 1):
                    tickets.append(
                        TicketModel(
                            event_id=event_id,
                            section=section.get("name", ""),
                            row=row.get("letter", ""),
                            seat_number=str(seat_number),
                            price=int(section.get("price", 0)),
                        )
                    )
        self.db.add_all(tickets)
        self.db.flush()
        return [ticket_to_domain(t) for t in tickets]

    def reserve(self, ticket_ids: list[UUID], booking_id: UUID, expires_at: datetime) -> None:
        for ticket_id in ticket_ids:
            result = cast(
                CursorResult,
                self.db.execute(
                    update(TicketModel)
                    .where(
                        TicketModel.id == ticket_id,
                        TicketModel.status == TICKET_AVAILABLE,
                    )
                    .values(
                        status=TICKET_RESERVED,
                        booking_id=booking_id,
                        expires_at=expires_at,
                    )
                    .execution_options(synchronize_session=False)
                ),
            )
            if result.rowcount != 1:
                raise SeatUnavailableError(ticket_id)

    def release(self, ticket_ids: list[UUID], booking_id: UUID) -> None:
        self.db.execute(
            update(TicketModel)
            .where(
                TicketModel.id.in_(ticket_ids),
                TicketModel.booking_id == booking_id,
                TicketModel.status == TICKET_RESERVED,
            )
            .values(status=TICKET_AVAILABLE, booking_id=None, expires_at=None)
            .execution_options(synchronize_session=False)
        )

    def mark_sold(self, ticket_ids: list[UUID], booking_id: UUID) -> int:
        result = cast(
            CursorResult,
            self.db.execute(
                update(TicketModel)
                .where(
                    TicketModel.id.in_(ticket_ids),
                    TicketModel.booking_id == booking_id,
                    TicketModel.status == TICKET_RESERVED,
                )
                .values(status=TICKET_SOLD, expires_at=None)
                .execution_options(synchronize_session=False)
            ),
        )
        return result.rowcount or 0

    def sweep_expired(self) -> int:
        result = cast(
            CursorResult,
            self.db.execute(
                update(TicketModel)
                .where(
                    TicketModel.status == TICKET_RESERVED,
                    TicketModel.expires_at < func.now(),
                )
                .values(status=TICKET_AVAILABLE, booking_id=None, expires_at=None)
                .execution_options(synchronize_session=False)
            ),
        )
        return result.rowcount or 0

    def find_expired_reserved(self) -> list[tuple[UUID, UUID]]:
        """Return (ticket_id, event_id) for reservations that are about to be
        swept, so callers can notify viewers after the sweep commits."""
        result = self.db.execute(
            select(TicketModel.id, TicketModel.event_id).where(
                TicketModel.status == TICKET_RESERVED,
                TicketModel.expires_at < func.now(),
            )
        )
        return [(row[0], row[1]) for row in result.all()]
