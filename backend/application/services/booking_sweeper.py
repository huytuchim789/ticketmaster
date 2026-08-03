from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class BookingSweeper:
    """Release expired seat reservations and mark their bookings expired.

    Runs periodically (lifespan background task). Operates on its own session
    so it does not collide with request-scoped sessions.
    """

    def __init__(self, db_factory: Callable[[], Session]) -> None:
        self._db_factory = db_factory

    def sweep(self) -> tuple[int, int]:
        from infrastructure.database.repository.booking_repository import (
            BookingRepository,
        )
        from infrastructure.database.repository.ticket_repository import (
            TicketRepository,
        )

        db = self._db_factory()
        try:
            released = TicketRepository(db).sweep_expired()
            expired = BookingRepository(db).sweep_expired()
            db.commit()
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
