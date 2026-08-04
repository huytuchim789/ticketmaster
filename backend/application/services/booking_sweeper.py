from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from domain.entities.ticket import TICKET_AVAILABLE
from domain.interfaces.repositories.booking_repository import BookingRepository
from domain.interfaces.repositories.ticket_repository import TicketRepository
from domain.interfaces.services.seat_bus import SeatEventBus

logger = logging.getLogger(__name__)


class BookingSweeper:
    """Release expired seat reservations and mark their bookings expired.

    Runs periodically (lifespan background task). Operates on its own session
    so it does not collide with request-scoped sessions.
    """

    def __init__(
        self,
        db_factory: Callable[[], Session],
        ticket_repo_factory: Callable[[Session], TicketRepository],
        booking_repo_factory: Callable[[Session], BookingRepository],
        bus: SeatEventBus | None = None,
    ) -> None:
        self._db_factory = db_factory
        self._ticket_repo_factory = ticket_repo_factory
        self._booking_repo_factory = booking_repo_factory
        self._bus = bus

    def sweep(self) -> tuple[int, int]:
        db = self._db_factory()
        try:
            ticket_repo = self._ticket_repo_factory(db)
            booking_repo = self._booking_repo_factory(db)
            released_tickets = ticket_repo.find_expired_reserved()
            released = ticket_repo.sweep_expired()
            expired = booking_repo.sweep_expired()
            db.commit()
            if self._bus is not None:
                for ticket_id, event_id in released_tickets:
                    self._bus.publish(str(event_id), str(ticket_id), TICKET_AVAILABLE)
            logger.info(
                "booking sweeper: released=%d tickets, expired=%d bookings",
                released,
                expired,
            )
            return released, expired
        except Exception:
            db.rollback()
            logger.exception("booking sweeper failed")
            raise
        finally:
            db.close()
