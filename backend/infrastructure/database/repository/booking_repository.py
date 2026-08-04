from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session, selectinload

from domain.entities import Booking
from infrastructure.database.mappers import booking_to_domain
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

    def save(self, booking: Booking) -> Booking:
        model = self.db.get(BookingModel, booking.id)
        if model is None:
            model = BookingModel(
                id=booking.id,
                user_id=booking.user_id,
                event_id=booking.event_id,
                idempotency_key=booking.idempotency_key,
            )
            self.db.add(model)
        model.quantity = booking.quantity
        model.total_price = booking.total_price
        model.status = booking.status
        model.payment_status = booking.payment_status
        model.payment_ref = booking.payment_ref
        model.payment_meta = booking.payment_meta
        model.expires_at = booking.expires_at
        self.db.commit()
        self.db.refresh(model)
        return booking_to_domain(model)

    def add_and_flush(self, booking: Booking) -> None:
        model = BookingModel(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            quantity=booking.quantity,
            total_price=booking.total_price,
            idempotency_key=booking.idempotency_key,
            status=booking.status,
            payment_status=booking.payment_status,
            expires_at=booking.expires_at,
        )
        self.db.add(model)
        self.db.flush()

    def find_by_id(self, booking_id: UUID) -> Booking | None:
        query = (
            select(BookingModel)
            .where(BookingModel.id == booking_id)
            .options(selectinload(BookingModel.seats))
        )
        booking = self.db.execute(query).scalars().first()
        return booking_to_domain(booking) if booking is not None else None

    def find_by_id_and_user(self, booking_id: UUID, user_id: UUID) -> Booking | None:
        query = (
            select(BookingModel)
            .where(
                BookingModel.id == booking_id,
                BookingModel.user_id == user_id,
            )
            .options(selectinload(BookingModel.seats))
        )
        booking = self.db.execute(query).scalars().first()
        return booking_to_domain(booking) if booking is not None else None

    def find_by_idempotency(self, user_id: UUID, idempotency_key: str) -> Booking | None:
        query = (
            select(BookingModel)
            .where(
                BookingModel.user_id == user_id,
                BookingModel.idempotency_key == idempotency_key,
            )
            .options(selectinload(BookingModel.seats))
        )
        booking = self.db.execute(query).scalars().first()
        return booking_to_domain(booking) if booking is not None else None

    def find_by_payment_ref(self, payment_ref: str) -> Booking | None:
        query = (
            select(BookingModel)
            .where(BookingModel.payment_ref == payment_ref)
            .options(selectinload(BookingModel.seats))
        )
        booking = self.db.execute(query).scalars().first()
        return booking_to_domain(booking) if booking is not None else None

    def list_by_user(self, user_id: UUID, page: int, limit: int) -> tuple[list[Booking], int]:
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
        return [booking_to_domain(b) for b in items], total

    def confirm(self, booking: Booking, payment_ref: str, payment_meta: dict) -> Booking:
        model = self.db.get(BookingModel, booking.id)
        if model is None:
            raise ValueError(f"Booking {booking.id} not found")
        model.status = BOOKING_CONFIRMED
        model.payment_status = PAYMENT_PAID
        model.payment_ref = payment_ref
        model.payment_meta = payment_meta
        model.paid_at = datetime.now(UTC)
        model.expires_at = None
        self.db.commit()
        self.db.refresh(model)
        return booking_to_domain(model)

    def cancel(self, booking: Booking) -> Booking:
        model = self.db.get(BookingModel, booking.id)
        if model is None:
            raise ValueError(f"Booking {booking.id} not found")
        model.status = BOOKING_CANCELLED
        model.cancelled_at = datetime.now(UTC)
        model.expires_at = None
        self.db.commit()
        self.db.refresh(model)
        return booking_to_domain(model)

    def mark_expired(self, booking: Booking) -> Booking:
        model = self.db.get(BookingModel, booking.id)
        if model is None:
            raise ValueError(f"Booking {booking.id} not found")
        model.status = BOOKING_EXPIRED
        model.expires_at = None
        self.db.commit()
        self.db.refresh(model)
        return booking_to_domain(model)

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
