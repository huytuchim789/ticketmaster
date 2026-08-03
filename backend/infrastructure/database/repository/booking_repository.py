from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session, selectinload

from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.models.booking import (
    BOOKING_CANCELLED,
    BOOKING_CONFIRMED,
    BOOKING_EXPIRED,
    BOOKING_RESERVED,
    PAYMENT_PAID,
)


@dataclass
class BookingRepository:
    db: Session

    def save(self, booking: BookingModel) -> BookingModel:
        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def add_and_flush(self, booking: BookingModel) -> None:
        self.db.add(booking)
        self.db.flush()

    def find_by_id(self, booking_id: UUID) -> BookingModel | None:
        query = (
            select(BookingModel)
            .where(BookingModel.id == booking_id)
            .options(selectinload(BookingModel.seats))
        )
        return self.db.execute(query).scalars().first()

    def find_by_id_and_user(self, booking_id: UUID, user_id: UUID) -> BookingModel | None:
        query = (
            select(BookingModel)
            .where(
                BookingModel.id == booking_id,
                BookingModel.user_id == user_id,
            )
            .options(selectinload(BookingModel.seats))
        )
        return self.db.execute(query).scalars().first()

    def find_by_idempotency(self, user_id: UUID, idempotency_key: str) -> BookingModel | None:
        query = (
            select(BookingModel)
            .where(
                BookingModel.user_id == user_id,
                BookingModel.idempotency_key == idempotency_key,
            )
            .options(selectinload(BookingModel.seats))
        )
        return self.db.execute(query).scalars().first()

    def find_by_payment_ref(self, payment_ref: str) -> BookingModel | None:
        query = (
            select(BookingModel)
            .where(BookingModel.payment_ref == payment_ref)
            .options(selectinload(BookingModel.seats))
        )
        return self.db.execute(query).scalars().first()

    def list_by_user(self, user_id: UUID, page: int, limit: int) -> tuple[list[BookingModel], int]:
        base = BookingModel.user_id == user_id
        total = self.db.execute(select(func.count(BookingModel.id)).where(base)).scalar_one()
        items = list(
            self.db.execute(
                select(BookingModel)
                .where(base)
                .options(selectinload(BookingModel.seats))
                .order_by(BookingModel.created_at.desc())
                .offset((page - 1) * limit)
                .limit(limit)
            ).scalars()
        )
        return items, total

    def confirm(self, booking: BookingModel, payment_ref: str, payment_meta: dict) -> BookingModel:
        booking.status = BOOKING_CONFIRMED
        booking.payment_status = PAYMENT_PAID
        booking.payment_ref = payment_ref
        booking.payment_meta = payment_meta
        booking.paid_at = datetime.now(UTC)
        booking.expires_at = None
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def cancel(self, booking: BookingModel) -> BookingModel:
        booking.status = BOOKING_CANCELLED
        booking.cancelled_at = datetime.now(UTC)
        booking.expires_at = None
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def mark_expired(self, booking: BookingModel) -> BookingModel:
        booking.status = BOOKING_EXPIRED
        booking.expires_at = None
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def sweep_expired(self) -> int:
        """Mark expired reservations expired. Does not commit; callers
        (e.g. the background sweeper) manage the transaction so ticket and
        booking sweeps stay atomic together."""
        result = cast(
            CursorResult,
            self.db.execute(
                update(BookingModel)
                .where(
                    BookingModel.status == BOOKING_RESERVED,
                    BookingModel.expires_at < func.now(),
                )
                .values(status=BOOKING_EXPIRED, expires_at=None)
                .execution_options(synchronize_session=False)
            ),
        )
        return result.rowcount or 0
