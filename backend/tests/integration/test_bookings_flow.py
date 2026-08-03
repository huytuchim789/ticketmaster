import json
import time
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import new as hmac_new
from uuid import uuid4

import pytest
import stripe
from fastapi.testclient import TestClient

from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.models import Ticket as TicketModel
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from interfaces.api.deps import get_stripe_client
from main import app

SEAT_MAP = {
    "sections": [
        {
            "name": "VIP",
            "price": 1000,
            "rows": [{"letter": "A", "seats": 2}, {"letter": "B", "seats": 2}],
        }
    ]
}


def _future(hours: int = 2) -> datetime:
    return datetime.now(UTC) + timedelta(hours=hours)


def _create_event(client: TestClient) -> tuple[dict, list[dict]]:
    venue = client.post(
        "/api/v1/venues",
        json={
            "name": "Stadium",
            "address": "1 ABC",
            "city": "HCM",
            "capacity": 100,
            "seatMap": SEAT_MAP,
        },
    )
    assert venue.status_code == 201, venue.text
    event = client.post(
        "/api/v1/events",
        json={
            "venueId": venue.json()["id"],
            "name": "Concert",
            "description": "d",
            "startDate": _future(2).isoformat(),
            "endDate": _future(5).isoformat(),
            "performerIds": [],
        },
    )
    assert event.status_code == 201, event.text
    tickets = client.get(f"/api/v1/events/{event.json()['id']}/tickets").json()["items"]
    return event.json(), tickets


def _register(client: TestClient) -> dict[str, str]:
    email = f"book-{uuid4().hex[:10]}@test.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={"name": "Booker", "email": email, "password": "secret123"},
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _signed_event(payment_intent_id: str, secret: str) -> tuple[bytes, str]:
    event = {
        "id": f"evt_{uuid4().hex}",
        "object": "event",
        "created": int(time.time()),
        "type": "payment_intent.succeeded",
        "data": {"object": {"id": payment_intent_id, "status": "succeeded"}},
    }
    payload = json.dumps(event).encode()
    created = int(time.time())
    signature = hmac_new(secret.encode(), b"%d.%s" % (created, payload), sha256).hexdigest()
    header = f"t={created},v1={signature}"
    return payload, header


class _FakeStripe:
    def __init__(self, status: str = "requires_payment_method") -> None:
        self.status = status
        self.retrieve_count = 0
        self.create_count = 0

    def create_payment_intent(
        self, amount: int, currency: str, metadata: dict | None = None
    ) -> dict:
        self.create_count += 1
        return {
            "id": "pi_fake",
            "client_secret": "pi_fake_secret_x",
            "status": "requires_payment_method",
        }

    def retrieve_payment_intent(self, payment_intent_id: str) -> dict:
        self.retrieve_count += 1
        return {
            "id": payment_intent_id,
            "client_secret": "pi_fake_secret_x",
            "status": self.status,
        }

    def verify_webhook(self, payload: bytes, signature: str, secret: str) -> dict:
        raise AssertionError("verify_webhook should not be called")


def _override_stripe(status: str = "requires_payment_method") -> _FakeStripe:
    fake = _FakeStripe(status)
    app.dependency_overrides[get_stripe_client] = lambda: fake
    return fake


def test_create_booking_reserves_and_replays_idempotently(client, db_session) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]

    first = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-1"},
        headers=headers,
    )
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["status"] == "reserved"
    assert body["quantity"] == 2
    assert body["totalPrice"] == 2000
    assert {s["id"] for s in body["seats"]} == set(two)

    replay = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-1"},
        headers=headers,
    )
    assert replay.status_code == 200
    assert replay.json()["id"] == body["id"]

    state = client.get(f"/api/v1/events/{tickets[0]['eventId']}/tickets").json()["items"]
    reserved = {t["id"] for t in state if t["status"] == "reserved"}
    assert reserved == set(two)


def test_oversell_is_rejected(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    all_ids = [t["id"] for t in tickets]

    first = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": all_ids, "idempotencyKey": "idem-a"},
        headers=headers,
    )
    assert first.status_code == 201, first.text

    second_user = _register(client)
    again = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": all_ids, "idempotencyKey": "idem-b"},
        headers=second_user,
    )
    assert again.status_code == 409
    assert again.json()["detail"] == "Some seats are no longer available"


def test_same_user_cannot_hold_two_active_bookings(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    first_two = [t["id"] for t in tickets[:2]]
    last_two = [t["id"] for t in tickets[2:]]

    first = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": first_two, "idempotencyKey": "idem-1"},
        headers=headers,
    )
    assert first.status_code == 201, first.text

    second = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": last_two, "idempotencyKey": "idem-2"},
        headers=headers,
    )
    assert second.status_code == 409
    assert second.json()["detail"] == "You already have an active booking for this event"


def test_cancel_booking_releases_seats(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]

    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-c"},
        headers=headers,
    )
    assert created.status_code == 201
    booking_id = created.json()["id"]

    cancelled = client.delete(f"/api/v1/bookings/{booking_id}", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    state = client.get(f"/api/v1/events/{tickets[0]['eventId']}/tickets").json()["items"]
    available = {t["id"] for t in state if t["status"] == "available"}
    assert set(two).issubset(available)
    assert len(available) == len(tickets)


def test_list_and_get_bookings(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]

    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-l"},
        headers=headers,
    )
    assert created.status_code == 201

    listing = client.get("/api/v1/bookings", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == created.json()["id"]

    got = client.get(f"/api/v1/bookings/{created.json()['id']}", headers=headers)
    assert got.status_code == 200
    assert got.json()["eventId"] == tickets[0]["eventId"]

    other = client.get(f"/api/v1/bookings/{created.json()['id']}", headers=_register(client))
    assert other.status_code == 404


def test_checkout_reuses_payment_intent(client, monkeypatch) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-r"},
        headers=headers,
    )
    booking_id = created.json()["id"]

    fake = _override_stripe()
    first = client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    assert first.status_code == 200
    assert first.json()["paymentIntentId"] == "pi_fake"

    second = client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    assert second.status_code == 200
    assert fake.retrieve_count == 1
    assert fake.create_count == 1


@pytest.fixture()
def localstripe_up():
    stripe.api_key = "sk_test_localstripe"
    stripe.api_base = "http://localhost:8420"
    try:
        stripe.PaymentIntent.create(amount=1, currency="usd")
    except Exception:
        pytest.skip("localstripe not reachable on :8420")
    return True


def test_checkout_and_signed_webhook_confirms_booking(
    client, db_session, localstripe_up, monkeypatch
) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-w"},
        headers=headers,
    )
    assert created.status_code == 201
    booking_id = created.json()["id"]

    checkout = client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    assert checkout.status_code == 200, checkout.text
    payment_intent_id = checkout.json()["paymentIntentId"]
    assert payment_intent_id.startswith("pi_")

    intent = stripe.PaymentIntent.retrieve(payment_intent_id)
    assert intent["status"] == "requires_payment_method"
    assert intent["metadata"]["booking_id"] == booking_id
    assert intent["amount"] == 2000

    monkeypatch.setattr("infrastructure.config.settings.stripe_webhook_secret", "whsec_test")
    payload, header = _signed_event(payment_intent_id, "whsec_test")
    webhook = client.post(
        "/api/v1/payments/stripe/webhook",
        content=payload,
        headers={"Content-Type": "application/json", "Stripe-Signature": header},
    )
    assert webhook.status_code == 200, webhook.text

    confirmed = client.get(f"/api/v1/bookings/{booking_id}", headers=headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"
    assert confirmed.json()["paymentStatus"] == "paid"
    assert confirmed.json()["paidAt"] is not None

    state = client.get(f"/api/v1/events/{tickets[0]['eventId']}/tickets").json()["items"]
    sold = {t["id"] for t in state if t["status"] == "sold"}
    assert sold == set(two)

    replay = client.post(
        "/api/v1/payments/stripe/webhook",
        content=payload,
        headers={"Content-Type": "application/json", "Stripe-Signature": header},
    )
    assert replay.status_code == 200
    after = client.get(f"/api/v1/bookings/{booking_id}", headers=headers)
    assert after.json()["status"] == "confirmed"


def test_webhook_ignores_unrelated_event(client) -> None:
    payload = json.dumps({"type": "charge.refunded", "data": {"object": {"id": "ch_1"}}}).encode()
    resp = client.post(
        "/api/v1/payments/stripe/webhook",
        content=payload,
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"received": True}


def test_pay_requires_succeeded_intent(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-p1"},
        headers=headers,
    )
    booking_id = created.json()["id"]

    _override_stripe(status="requires_payment_method")
    client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    pay = client.post(f"/api/v1/bookings/{booking_id}/pay", headers=headers)
    assert pay.status_code == 409
    assert pay.json()["detail"] == "Payment has not succeeded yet"


def test_pay_confirms_when_succeeded(client) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-p2"},
        headers=headers,
    )
    booking_id = created.json()["id"]

    _override_stripe(status="succeeded")
    client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    pay = client.post(f"/api/v1/bookings/{booking_id}/pay", headers=headers)
    assert pay.status_code == 200
    assert pay.json()["status"] == "confirmed"


def test_pay_simulates_payment_when_dev_flag_enabled(client, monkeypatch) -> None:
    monkeypatch.setattr("infrastructure.config.settings.payment_simulate_dev", True)
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-p3"},
        headers=headers,
    )
    booking_id = created.json()["id"]

    _override_stripe(status="requires_payment_method")
    client.post(f"/api/v1/bookings/{booking_id}/checkout", headers=headers)
    pay = client.post(f"/api/v1/bookings/{booking_id}/pay", headers=headers)
    assert pay.status_code == 200
    assert pay.json()["status"] == "confirmed"
    assert pay.json()["paymentStatus"] == "paid"

    state = client.get(f"/api/v1/events/{tickets[0]['eventId']}/tickets").json()["items"]
    sold = {t["id"] for t in state if t["status"] == "sold"}
    assert sold == set(two)


def test_sweeper_expires_stale_reservations(client, db_session) -> None:
    _, tickets = _create_event(client)
    headers = _register(client)
    two = [t["id"] for t in tickets[:2]]
    created = client.post(
        "/api/v1/bookings",
        json={"eventId": tickets[0]["eventId"], "seatIds": two, "idempotencyKey": "idem-s"},
        headers=headers,
    )
    booking_id = created.json()["id"]
    past = datetime.now(UTC) - timedelta(minutes=1)

    booking = db_session.get(BookingModel, booking_id)
    booking.expires_at = past
    for t in db_session.query(TicketModel).filter(TicketModel.booking_id == booking_id):
        t.expires_at = past
    db_session.commit()

    released = TicketRepository(db_session).sweep_expired()
    expired = BookingRepository(db_session).sweep_expired()
    db_session.commit()

    assert released == 2
    assert expired == 1
    got = client.get(f"/api/v1/bookings/{booking_id}", headers=headers)
    assert got.json()["status"] == "expired"


def test_seat_stream_sends_snapshot_and_updates(client, monkeypatch) -> None:
    _, tickets = _create_event(client)
    event_id = tickets[0]["eventId"]
    first_ticket = tickets[0]["id"]

    async def fake_stream(channel, formatter=None):
        assert channel == f"seats:{event_id}"
        yield formatter(f"{first_ticket}:reserved")

    monkeypatch.setattr("interfaces.api.v1.events.stream_channel", fake_stream)

    with client.stream("GET", f"/api/v1/events/{event_id}/tickets/stream") as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        lines: list[str] = []
        for line in response.iter_lines():
            lines.append(line)
            if '"ticketId":' in "\n".join(lines):
                break

    body = "\n".join(lines)
    assert "event: snapshot" in body
    assert f'"id": "{first_ticket}"' in body
    assert '"status": "available"' in body
    assert "event: seat_changed" in body
    assert f'"ticketId": "{first_ticket}"' in body
    assert '"status": "reserved"' in body


def test_seat_events_published_on_reserve_cancel_and_pay(client) -> None:
    from interfaces.api.deps import get_seat_event_bus

    published: list[tuple[str, str, str]] = []

    class SpyBus:
        def publish(self, event_id: str, ticket_id: str, status: str) -> None:
            published.append((event_id, ticket_id, status))

    app.dependency_overrides[get_seat_event_bus] = lambda: SpyBus()
    try:
        _, tickets = _create_event(client)
        event_id = tickets[0]["eventId"]
        headers = _register(client)
        first_two = [t["id"] for t in tickets[:2]]
        third = tickets[2]["id"]

        created = client.post(
            "/api/v1/bookings",
            json={
                "eventId": event_id,
                "seatIds": first_two,
                "idempotencyKey": "idem-e1",
            },
            headers=headers,
        )
        booking_id = created.json()["id"]
        reserved = {t for _, t, s in published if s == "reserved"}
        assert reserved == set(first_two)

        cancel = client.delete(f"/api/v1/bookings/{booking_id}", headers=headers)
        assert cancel.status_code == 200, cancel.text
        released = {t for _, t, s in published if s == "available"}
        assert released == set(first_two)

        second = client.post(
            "/api/v1/bookings",
            json={
                "eventId": event_id,
                "seatIds": [third],
                "idempotencyKey": "idem-e2",
            },
            headers=headers,
        )
        assert second.status_code == 201, second.text
        second_id = second.json()["id"]

        _override_stripe(status="succeeded")
        client.post(f"/api/v1/bookings/{second_id}/checkout", headers=headers)
        client.post(f"/api/v1/bookings/{second_id}/pay", headers=headers)
        sold = {t for _, t, s in published if s == "sold"}
        assert sold == {third}

        for event_id_pub, _ticket_id, _ in published:
            assert event_id_pub == event_id
    finally:
        app.dependency_overrides.pop(get_seat_event_bus, None)
