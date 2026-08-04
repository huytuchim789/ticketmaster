from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from application.services.booking_service import (
    BookingConflictError,
    BookingNotFoundError,
    CancelBooking,
    CheckoutBooking,
    ConfirmPayment,
    CreateBooking,
    GetBooking,
    HandleStripeWebhook,
    ListBookings,
    PayBooking,
    PaymentNotSucceededError,
)
from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.models import Ticket as TicketModel

# Keep the "wrong path" test deterministic by importing real constants.
from infrastructure.database.models.booking import BOOKING_RESERVED
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.ticket_repository import (
    SeatUnavailableError,
    TicketRepository,
)
from interfaces.schemas.generated import BookingCreateRequest


def make_booking(
    *,
    status: str = BOOKING_RESERVED,
    payment_ref: str | None = None,
    payment_meta: dict | None = None,
    seats: list[TicketModel] | None = None,
) -> BookingModel:
    return BookingModel(
        id=uuid4(),
        user_id=uuid4(),
        event_id=uuid4(),
        quantity=2,
        total_price=2000,
        status=status,
        payment_ref=payment_ref,
        payment_meta=payment_meta or {},
        idempotency_key="k",
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
        seats=seats or [],
    )


def make_ticket() -> TicketModel:
    return TicketModel(
        id=uuid4(),
        event_id=uuid4(),
        section="VIP",
        row="A",
        seat_number="1",
        price=1000,
    )


def make_booking_repo() -> Any:
    repo = MagicMock(spec=BookingRepository)
    repo.find_by_idempotency.return_value = None
    return repo


def make_ticket_repo() -> Any:
    return MagicMock(spec=TicketRepository)


def make_event_repo() -> Any:
    return MagicMock(spec=EventRepository)


def make_stripe(status: str = "succeeded") -> MagicMock:
    client = MagicMock()
    client.retrieve_payment_intent.return_value = {
        "id": "pi_test",
        "client_secret": "pi_test_secret_x",
        "status": status,
    }
    client.create_payment_intent.return_value = {
        "id": "pi_new",
        "client_secret": "pi_new_secret_x",
    }
    return client


def _body(seat_ids: list[UUID] | None = None) -> BookingCreateRequest:
    return BookingCreateRequest(
        eventId=uuid4(),
        seatIds=seat_ids or [uuid4(), uuid4()],
        idempotencyKey="idem-1",
    )


class TestCreateBooking:
    def test_idempotent_replay_returns_existing(self) -> None:
        booking_repo = make_booking_repo()
        booking = make_booking()
        booking_repo.find_by_idempotency.return_value = booking

        result, created = CreateBooking().execute(
            MagicMock(),
            booking_repo,
            make_ticket_repo(),
            make_event_repo(),
            uuid4(),
            _body(),
        )

        assert created is False
        assert result is booking
        booking_repo.add_and_flush.assert_not_called()

    def test_event_not_found_raises(self) -> None:
        event_repo = make_event_repo()
        event_repo.find_by_id.return_value = None

        with pytest.raises(BookingNotFoundError):
            CreateBooking().execute(
                MagicMock(),
                make_booking_repo(),
                make_ticket_repo(),
                event_repo,
                uuid4(),
                _body(),
            )

    def test_seats_missing_raises(self) -> None:
        event_repo = make_event_repo()
        event = MagicMock(id=uuid4())
        event_repo.find_by_id.return_value = event
        ticket_repo = make_ticket_repo()
        ticket_repo.find_by_ids.return_value = [make_ticket()]

        with pytest.raises(BookingConflictError, match="do not exist"):
            CreateBooking().execute(
                MagicMock(),
                make_booking_repo(),
                ticket_repo,
                event_repo,
                uuid4(),
                _body(),
            )

    def test_seat_belongs_to_other_event_raises(self) -> None:
        event_repo = make_event_repo()
        event = MagicMock(id=uuid4())
        event_repo.find_by_id.return_value = event
        ticket_repo = make_ticket_repo()
        other = make_ticket()
        other.event_id = uuid4()
        ticket_repo.find_by_ids.return_value = [other, other]

        with pytest.raises(BookingConflictError, match="belong to the event"):
            CreateBooking().execute(
                MagicMock(),
                make_booking_repo(),
                ticket_repo,
                event_repo,
                uuid4(),
                _body(),
            )

    def test_seat_unavailable_rolls_back(self) -> None:
        booking_repo = make_booking_repo()
        event_repo = make_event_repo()
        event = MagicMock(id=uuid4())
        event_repo.find_by_id.return_value = event
        ticket_repo = make_ticket_repo()
        ticket = make_ticket()
        ticket.event_id = event.id
        ticket_repo.find_by_ids.return_value = [ticket]
        ticket_repo.reserve.side_effect = SeatUnavailableError(uuid4())
        db = MagicMock()

        with pytest.raises(BookingConflictError, match="no longer available"):
            CreateBooking().execute(
                db,
                booking_repo,
                ticket_repo,
                event_repo,
                uuid4(),
                _body([ticket.id]),
            )

        db.rollback.assert_called_once()
        booking_repo.save.assert_not_called()

    def test_active_booking_conflict_on_insert(self) -> None:
        booking_repo = make_booking_repo()
        booking_repo.add_and_flush.side_effect = IntegrityError("stmt", {}, Exception("dup"))
        event_repo = make_event_repo()
        event = MagicMock(id=uuid4())
        event_repo.find_by_id.return_value = event
        ticket_repo = make_ticket_repo()
        ticket = make_ticket()
        ticket.event_id = event.id
        ticket_repo.find_by_ids.return_value = [ticket]
        db = MagicMock()

        with pytest.raises(BookingConflictError, match="active booking"):
            CreateBooking().execute(
                db,
                booking_repo,
                ticket_repo,
                event_repo,
                uuid4(),
                _body([ticket.id]),
            )

        db.rollback.assert_called_once()
        booking_repo.save.assert_not_called()

    def test_success_reserves_and_saves(self) -> None:
        booking_repo = make_booking_repo()
        event_repo = make_event_repo()
        event = MagicMock(id=uuid4())
        event_repo.find_by_id.return_value = event
        ticket_repo = make_ticket_repo()
        seats = [make_ticket(), make_ticket()]
        for s in seats:
            s.event_id = event.id
        ticket_repo.find_by_ids.return_value = seats
        booking = make_booking()
        booking_repo.save.return_value = booking

        result, created = CreateBooking().execute(
            MagicMock(),
            booking_repo,
            ticket_repo,
            event_repo,
            uuid4(),
            _body([s.id for s in seats]),
        )

        assert created is True
        assert result.quantity == 2
        assert result.total_price == 2000
        booking_repo.add_and_flush.assert_called_once()
        booking_repo.save.assert_called_once_with(result)
        seat_ids, booking_id, expires = ticket_repo.reserve.call_args.args
        assert seat_ids == [s.id for s in seats]
        assert booking_id == result.id
        assert expires > datetime.now(UTC)


class TestGetAndList:
    def test_get_found(self) -> None:
        repo = make_booking_repo()
        booking = make_booking()
        repo.find_by_id_and_user.return_value = booking

        assert GetBooking().execute(repo, uuid4(), booking.id) is booking

    def test_get_not_found_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = None

        with pytest.raises(BookingNotFoundError):
            GetBooking().execute(repo, uuid4(), uuid4())

    def test_list_delegates(self) -> None:
        repo = make_booking_repo()
        booking = make_booking()
        repo.list_by_user.return_value = ([booking], 1)

        items, total = ListBookings().execute(repo, uuid4(), page=2, limit=5)

        assert items == [booking]
        assert total == 1
        repo.list_by_user.assert_called_once()


class TestCancelBooking:
    def test_not_found_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = None

        with pytest.raises(BookingNotFoundError):
            CancelBooking().execute(MagicMock(), repo, make_ticket_repo(), uuid4(), uuid4())

    def test_confirmed_booking_cannot_be_cancelled(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = make_booking(status="confirmed")

        with pytest.raises(BookingConflictError, match="cannot be cancelled"):
            CancelBooking().execute(MagicMock(), repo, make_ticket_repo(), uuid4(), uuid4())

    def test_success_releases_seats(self) -> None:
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        seats = [make_ticket(), make_ticket()]
        booking = make_booking(seats=seats)
        repo.find_by_id_and_user.return_value = booking
        repo.cancel.return_value = booking

        result = CancelBooking().execute(MagicMock(), repo, ticket_repo, uuid4(), booking.id)

        assert result is booking
        released, booking_id = ticket_repo.release.call_args.args
        assert released == [s.id for s in seats]
        assert booking_id == booking.id
        repo.cancel.assert_called_once_with(booking)


class TestConfirmPayment:
    def test_no_booking_returns_none(self) -> None:
        repo = make_booking_repo()
        repo.find_by_payment_ref.return_value = None

        result = ConfirmPayment(MagicMock(), repo, make_ticket_repo()).execute(MagicMock(), "pi_x")

        assert result is None

    def test_already_confirmed_is_noop(self) -> None:
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        booking = make_booking(status="confirmed")
        repo.find_by_payment_ref.return_value = booking

        result = ConfirmPayment(MagicMock(), repo, ticket_repo).execute(MagicMock(), "pi_x")

        assert result is booking
        ticket_repo.mark_sold.assert_not_called()

    def test_success_marks_tickets_sold_and_confirms(self) -> None:
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        seats = [make_ticket(), make_ticket()]
        booking = make_booking(seats=seats)
        repo.find_by_payment_ref.return_value = booking
        ticket_repo.mark_sold.return_value = len(seats)
        repo.confirm.return_value = booking

        result = ConfirmPayment(MagicMock(), repo, ticket_repo).execute(MagicMock(), "pi_x")

        assert result is booking
        sold, booking_id = ticket_repo.mark_sold.call_args.args
        assert sold == [s.id for s in seats]
        repo.confirm.assert_called_once_with(booking, "pi_x", booking.payment_meta)

    def test_partial_sold_rolls_back(self) -> None:
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        booking = make_booking(seats=[make_ticket(), make_ticket()])
        repo.find_by_payment_ref.return_value = booking
        ticket_repo.mark_sold.return_value = 1
        db = MagicMock()

        with pytest.raises(BookingConflictError, match="lock all seats"):
            ConfirmPayment(db, repo, ticket_repo).execute(db, "pi_x")

        db.rollback.assert_called_once()
        repo.confirm.assert_not_called()


class TestCheckoutBooking:
    def test_not_found_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = None

        with pytest.raises(BookingNotFoundError):
            CheckoutBooking().execute(MagicMock(), repo, MagicMock(), uuid4(), uuid4())

    def test_not_reserved_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = make_booking(status="confirmed")

        with pytest.raises(BookingConflictError, match="not reservable"):
            CheckoutBooking().execute(MagicMock(), repo, MagicMock(), uuid4(), uuid4())

    def test_reuses_existing_payment_intent(self) -> None:
        repo = make_booking_repo()
        stripe_client = make_stripe()
        booking = make_booking(payment_ref="pi_existing")
        repo.find_by_id_and_user.return_value = booking

        resp = CheckoutBooking().execute(MagicMock(), repo, stripe_client, uuid4(), booking.id)

        assert resp.paymentIntentId == "pi_test"
        stripe_client.retrieve_payment_intent.assert_called_once_with("pi_existing")
        stripe_client.create_payment_intent.assert_not_called()

    def test_creates_payment_intent_and_persists_ref(self) -> None:
        repo = make_booking_repo()
        stripe_client = make_stripe()
        booking = make_booking()
        repo.find_by_id_and_user.return_value = booking
        db = MagicMock()

        resp = CheckoutBooking().execute(db, repo, stripe_client, uuid4(), booking.id)

        assert resp.paymentIntentId == "pi_new"
        kwargs = stripe_client.create_payment_intent.call_args.kwargs
        assert kwargs["amount"] == 2000
        assert kwargs["currency"] == "usd"
        assert kwargs["metadata"] == {"booking_id": str(booking.id)}
        assert booking.payment_ref == "pi_new"
        assert booking.payment_meta == {"id": "pi_new", "client_secret": "pi_new_secret_x"}
        db.commit.assert_called_once()


class TestPayBooking:
    def test_not_found_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = None

        with pytest.raises(BookingNotFoundError):
            PayBooking(MagicMock(), repo, make_ticket_repo(), MagicMock()).execute(uuid4(), uuid4())

    def test_not_reserved_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = make_booking(status="confirmed")

        with pytest.raises(BookingConflictError, match="cannot be paid"):
            PayBooking(MagicMock(), repo, make_ticket_repo(), MagicMock()).execute(uuid4(), uuid4())

    def test_no_payment_ref_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = make_booking()

        with pytest.raises(BookingConflictError, match="Checkout first"):
            PayBooking(MagicMock(), repo, make_ticket_repo(), MagicMock()).execute(uuid4(), uuid4())

    def test_payment_not_succeeded_raises(self) -> None:
        repo = make_booking_repo()
        repo.find_by_id_and_user.return_value = make_booking(payment_ref="pi_pending")
        stripe_client = make_stripe(status="requires_payment_method")

        with pytest.raises(PaymentNotSucceededError):
            PayBooking(MagicMock(), repo, make_ticket_repo(), stripe_client).execute(
                uuid4(), uuid4()
            )

    def test_simulate_dev_confirms_without_succeeded_intent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("infrastructure.config.settings.payment_simulate_dev", True)
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        stripe_client = make_stripe(status="requires_payment_method")
        booking = make_booking(payment_ref="pi_pending", seats=[make_ticket()])
        repo.find_by_id_and_user.return_value = booking
        repo.find_by_payment_ref.return_value = booking
        ticket_repo.mark_sold.return_value = 1
        repo.confirm.return_value = booking

        result = PayBooking(MagicMock(), repo, ticket_repo, stripe_client).execute(
            uuid4(), booking.id
        )

        assert result is booking
        repo.confirm.assert_called_once()

    def test_succeeded_payment_confirms_booking(self) -> None:
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        stripe_client = make_stripe(status="succeeded")
        booking = make_booking(payment_ref="pi_done", seats=[make_ticket()])
        repo.find_by_id_and_user.return_value = booking
        repo.find_by_payment_ref.return_value = booking
        ticket_repo.mark_sold.return_value = 1
        repo.confirm.return_value = booking

        result = PayBooking(MagicMock(), repo, ticket_repo, stripe_client).execute(
            uuid4(), booking.id
        )

        assert result is booking
        stripe_client.retrieve_payment_intent.assert_called_once_with("pi_done")
        repo.confirm.assert_called_once()


class TestHandleStripeWebhook:
    def _run(
        self,
        payload: bytes,
        *,
        secret: str,
        event: dict,
        db=None,
        repo=None,
        ticket_repo=None,
        stripe_client=None,
    ) -> Any:
        repo = repo or make_booking_repo()
        ticket_repo = ticket_repo or make_ticket_repo()
        client = stripe_client or MagicMock()
        handler = HandleStripeWebhook(db or MagicMock(), repo, ticket_repo, client)
        if secret:
            client.verify_webhook.return_value = event
        return handler.execute(payload, secret)

    def test_unrelated_event_is_ignored(self, monkeypatch) -> None:
        monkeypatch.setattr("infrastructure.config.settings.stripe_webhook_secret", "")
        payload = b'{"type":"charge.refunded"}'

        assert self._run(payload, secret="", event={}) is None

    def test_unsigned_payload_parsed_with_json(self, monkeypatch) -> None:
        monkeypatch.setattr("infrastructure.config.settings.stripe_webhook_secret", "")
        repo = make_booking_repo()
        ticket_repo = make_ticket_repo()
        event = {
            "type": "payment_intent.succeeded",
            "data": {"object": {"id": "pi_1"}},
        }
        payload = __import__("json").dumps(event).encode()

        result = self._run(payload, secret="", event={}, repo=repo, ticket_repo=ticket_repo)

        assert result == event
        repo.find_by_payment_ref.assert_called_once_with("pi_1")

    def test_verifies_signature_when_secret_set(self, monkeypatch) -> None:
        monkeypatch.setattr("infrastructure.config.settings.stripe_webhook_secret", "whsec_test")
        repo = make_booking_repo()
        event = {
            "type": "payment_intent.succeeded",
            "data": {"object": {"id": "pi_1"}},
        }
        client = MagicMock()
        client.verify_webhook.return_value = event

        result = self._run(
            b"payload", secret="whsec_test", event=event, repo=repo, stripe_client=client
        )

        assert result == event
        client.verify_webhook.assert_called_once()
