from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from application.exceptions import ConflictError, NotFoundError
from infrastructure.config import settings
from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.models.booking import BOOKING_RESERVED
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.ticket_repository import (
    SeatUnavailableError,
    TicketRepository,
)
from infrastructure.external.stripe import StripeClient
from interfaces.schemas.generated import BookingCreateRequest, CheckoutResponse


class BookingNotFoundError(NotFoundError):
    def __init__(self) -> None:
        super().__init__("Booking not found")


class BookingConflictError(ConflictError):
    pass


class PaymentNotSucceededError(ConflictError):
    def __init__(self) -> None:
        super().__init__("Payment has not succeeded yet")


@dataclass
class CreateBooking:
    def execute(
        self,
        db: Session,
        booking_repo: BookingRepository,
        ticket_repo: TicketRepository,
        event_repo: EventRepository,
        user_id: UUID,
        body: BookingCreateRequest,
    ) -> tuple[BookingModel, bool]:
        existing = booking_repo.find_by_idempotency(user_id, body.idempotencyKey)
        if existing is not None:
            return existing, False

        event = event_repo.find_by_id(str(body.eventId))
        if event is None:
            raise BookingNotFoundError

        tickets = ticket_repo.find_by_ids(body.seatIds)
        if len(tickets) != len(body.seatIds):
            raise BookingConflictError("Some seats do not exist")
        if any(t.event_id != event.id for t in tickets):
            raise BookingConflictError("Some seats do not belong to the event")

        expires_at = datetime.now(UTC) + timedelta(minutes=settings.hold_duration_minutes)
        booking = BookingModel(
            user_id=user_id,
            event_id=event.id,
            quantity=len(tickets),
            total_price=sum(t.price for t in tickets),
            idempotency_key=body.idempotencyKey,
            expires_at=expires_at,
        )
        # Insert the booking row first so the tickets' booking_id FK is
        # satisfied statement-by-statement (Postgres checks FK per statement).
        try:
            booking_repo.add_and_flush(booking)
        except IntegrityError:
            db.rollback()
            raise BookingConflictError(
                "You already have an active booking for this event"
            ) from None

        try:
            ticket_repo.reserve(body.seatIds, booking.id, expires_at)
        except SeatUnavailableError:
            db.rollback()
            raise BookingConflictError("Some seats are no longer available") from None

        booking_repo.save(booking)
        return booking, True


@dataclass
class GetBooking:
    def execute(
        self, booking_repo: BookingRepository, user_id: UUID, booking_id: UUID
    ) -> BookingModel:
        booking = booking_repo.find_by_id_and_user(booking_id, user_id)
        if booking is None:
            raise BookingNotFoundError
        return booking


@dataclass
class ListBookings:
    def execute(
        self,
        booking_repo: BookingRepository,
        user_id: UUID,
        page: int,
        limit: int,
    ) -> tuple[list[BookingModel], int]:
        return booking_repo.list_by_user(user_id, page, limit)


@dataclass
class CancelBooking:
    def execute(
        self,
        db: Session,
        booking_repo: BookingRepository,
        ticket_repo: TicketRepository,
        user_id: UUID,
        booking_id: UUID,
    ) -> BookingModel:
        booking = booking_repo.find_by_id_and_user(booking_id, user_id)
        if booking is None:
            raise BookingNotFoundError
        if booking.status not in (BOOKING_RESERVED, "expired"):
            raise BookingConflictError("Booking cannot be cancelled")
        ticket_repo.release([s.id for s in booking.seats], booking.id)
        return booking_repo.cancel(booking)


@dataclass
class ConfirmPayment:
    """Confirm a booking after its payment succeeded (idempotent).

    Shared by the explicit ``POST /pay`` endpoint and the Stripe webhook.
    """

    _db: Session = field(repr=False)
    booking_repo: BookingRepository = field(repr=False)
    ticket_repo: TicketRepository = field(repr=False)

    def execute(self, db: Session, payment_ref: str) -> BookingModel | None:
        booking = self.booking_repo.find_by_payment_ref(payment_ref)
        if booking is None or booking.status != BOOKING_RESERVED:
            return booking  # nothing to do (dedup / expired / already paid)
        sold = self.ticket_repo.mark_sold([s.id for s in booking.seats], booking.id)
        if sold != len(booking.seats):
            db.rollback()
            raise BookingConflictError("Could not lock all seats as paid")
        return self.booking_repo.confirm(booking, payment_ref, booking.payment_meta or {})


@dataclass
class CheckoutBooking:
    def execute(
        self,
        db: Session,
        booking_repo: BookingRepository,
        stripe_client: StripeClient,
        user_id: UUID,
        booking_id: UUID,
    ) -> CheckoutResponse:
        booking = booking_repo.find_by_id_and_user(booking_id, user_id)
        if booking is None:
            raise BookingNotFoundError
        if booking.status != BOOKING_RESERVED:
            raise BookingConflictError("Booking is not reservable for checkout")

        if booking.payment_ref:
            intent = stripe_client.retrieve_payment_intent(booking.payment_ref)
            return CheckoutResponse(
                paymentIntentId=intent["id"],
                clientSecret=intent["client_secret"],
            )

        intent = stripe_client.create_payment_intent(
            amount=booking.total_price,
            currency=settings.payment_currency,
            metadata={"booking_id": str(booking.id)},
        )
        booking.payment_ref = intent["id"]
        booking.payment_meta = intent
        db.commit()
        return CheckoutResponse(
            paymentIntentId=intent["id"],
            clientSecret=intent["client_secret"],
        )


@dataclass
class PayBooking:
    """Explicitly confirm payment from the client (server verifies Stripe)."""

    db: Session = field(repr=False)
    booking_repo: BookingRepository = field(repr=False)
    ticket_repo: TicketRepository = field(repr=False)
    stripe_client: StripeClient = field(repr=False)

    def execute(self, user_id: UUID, booking_id: UUID) -> BookingModel:
        booking = self.booking_repo.find_by_id_and_user(booking_id, user_id)
        if booking is None:
            raise BookingNotFoundError
        if booking.status != BOOKING_RESERVED:
            raise BookingConflictError("Booking cannot be paid")
        if not booking.payment_ref:
            raise BookingConflictError("Checkout first to start a payment")

        intent = self.stripe_client.retrieve_payment_intent(booking.payment_ref)
        simulate = settings.payment_simulate_dev and "localhost" in settings.stripe_api_base
        if intent.get("status") != "succeeded" and not simulate:
            raise PaymentNotSucceededError

        confirmed = ConfirmPayment(self.db, self.booking_repo, self.ticket_repo).execute(
            self.db, booking.payment_ref
        )
        if confirmed is None:
            raise PaymentNotSucceededError
        return confirmed


@dataclass
class HandleStripeWebhook:
    db: Session = field(repr=False)
    booking_repo: BookingRepository = field(repr=False)
    ticket_repo: TicketRepository = field(repr=False)
    stripe_client: StripeClient = field(repr=False)

    def execute(self, payload: bytes, signature: str) -> dict[str, Any] | None:
        secret = settings.stripe_webhook_secret
        if secret:
            event = self.stripe_client.verify_webhook(payload, signature, secret)
        else:
            event = _parse_webhook_payload(payload)

        if event.get("type") != "payment_intent.succeeded":
            return None

        payment_ref = event.get("data", {}).get("object", {}).get("id")
        if not payment_ref:
            return None

        confirm = ConfirmPayment(self.db, self.booking_repo, self.ticket_repo)
        confirm.execute(self.db, payment_ref)
        return event


def _parse_webhook_payload(payload: bytes) -> dict[str, Any]:
    import json

    return json.loads(payload)
