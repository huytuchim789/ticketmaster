from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from application.services.booking_service import (
    BookingNotFoundError,
    CancelBooking,
    CheckoutBooking,
    CreateBooking,
    GetBooking,
    HandleStripeWebhook,
    ListBookings,
    PayBooking,
)
from domain.entities.ticket import TICKET_AVAILABLE, TICKET_RESERVED, TICKET_SOLD
from domain.interfaces.repositories.booking_repository import BookingRepository
from domain.interfaces.repositories.event_repository import EventRepository
from domain.interfaces.repositories.ticket_repository import TicketRepository
from domain.interfaces.services.payment import PaymentGateway
from domain.interfaces.services.seat_bus import SeatEventBus
from infrastructure.config import settings
from interfaces.api.deps import (
    get_booking_repo,
    get_current_user,
    get_db,
    get_event_repo,
    get_seat_event_bus,
    get_stripe_client,
    get_ticket_repo,
)
from interfaces.api.mappers import to_booking_response
from interfaces.schemas.generated import (
    Booking,
    BookingCreateRequest,
    BookingListResponse,
    CheckoutResponse,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])
payments_router = APIRouter(prefix="/payments", tags=["payments"])


def _publish_seats(bus: SeatEventBus, event_id: UUID, seat_ids: list[UUID], status: str) -> None:
    for seat_id in seat_ids:
        bus.publish(str(event_id), str(seat_id), status)


@router.post("", response_model=Booking)
def create_booking(
    response: Response,
    body: BookingCreateRequest,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    event_repo: EventRepository = Depends(get_event_repo),
    bus: SeatEventBus = Depends(get_seat_event_bus),
) -> Booking:
    booking, created = CreateBooking().execute(
        db,
        booking_repo,
        ticket_repo,
        event_repo,
        user.id,
        body.eventId,
        body.seatIds,
        body.idempotencyKey,
        settings.hold_duration_minutes,
    )
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    if created:
        _publish_seats(bus, booking.event_id, [s.id for s in booking.seats], TICKET_RESERVED)
    return to_booking_response(booking)


@router.get("", response_model=BookingListResponse)
def list_bookings(
    page: int = 1,
    limit: int = 12,
    user=Depends(get_current_user),
    booking_repo: BookingRepository = Depends(get_booking_repo),
) -> BookingListResponse:
    items, total = ListBookings().execute(booking_repo, user.id, page, limit)
    return BookingListResponse(items=[to_booking_response(b) for b in items], total=total)


@router.get("/{booking_id}", response_model=Booking)
def get_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    booking_repo: BookingRepository = Depends(get_booking_repo),
) -> Booking:
    return to_booking_response(GetBooking().execute(booking_repo, user.id, booking_id))


@router.delete("/{booking_id}", response_model=Booking)
def cancel_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    bus: SeatEventBus = Depends(get_seat_event_bus),
) -> Booking:
    booking = booking_repo.find_by_id_and_user(booking_id, user.id)
    if booking is None:
        raise BookingNotFoundError
    seat_ids = [s.id for s in booking.seats]
    booking = CancelBooking().execute(db, booking_repo, ticket_repo, user.id, booking_id)
    _publish_seats(bus, booking.event_id, seat_ids, TICKET_AVAILABLE)
    return to_booking_response(booking)


@router.post("/{booking_id}/checkout", response_model=CheckoutResponse)
def checkout_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    payment_gateway: PaymentGateway = Depends(get_stripe_client),
) -> CheckoutResponse:
    result = CheckoutBooking(payment_currency=settings.payment_currency).execute(
        db, booking_repo, payment_gateway, user.id, booking_id
    )
    return CheckoutResponse(
        paymentIntentId=result.payment_intent_id, clientSecret=result.client_secret
    )


@router.post("/{booking_id}/pay", response_model=Booking)
def pay_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    payment_gateway: PaymentGateway = Depends(get_stripe_client),
    bus: SeatEventBus = Depends(get_seat_event_bus),
) -> Booking:
    booking = PayBooking(
        db,
        booking_repo,
        ticket_repo,
        payment_gateway,
        simulate_dev=settings.payment_simulate_dev,
    ).execute(user.id, booking_id)
    _publish_seats(bus, booking.event_id, [s.id for s in booking.seats], TICKET_SOLD)
    return to_booking_response(booking)


@payments_router.post("/stripe/webhook", response_model=dict)
async def stripe_webhook(
    request: Request,
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    payment_gateway: PaymentGateway = Depends(get_stripe_client),
    bus: SeatEventBus = Depends(get_seat_event_bus),
) -> dict:
    payload = await request.body()
    signature = request.headers.get("Stripe-Signature", "")
    result = HandleStripeWebhook(
        db, booking_repo, ticket_repo, payment_gateway, settings.stripe_webhook_secret
    ).execute(payload, signature)
    if result is not None and result.get("type") == "payment_intent.succeeded":
        payment_ref = result.get("data", {}).get("object", {}).get("id")
        if payment_ref:
            booking = booking_repo.find_by_payment_ref(payment_ref)
            if booking is not None:
                _publish_seats(bus, booking.event_id, [s.id for s in booking.seats], TICKET_SOLD)
    return result if result is not None else {"received": True}
