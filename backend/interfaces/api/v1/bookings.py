from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from application.use_cases.bookings import (
    CancelBooking,
    CheckoutBooking,
    CreateBooking,
    GetBooking,
    HandleStripeWebhook,
    ListBookings,
    PayBooking,
)
from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.event_repository import EventRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.external.stripe import StripeClient
from interfaces.api.deps import (
    get_booking_repo,
    get_current_user,
    get_db,
    get_event_repo,
    get_stripe_client,
    get_ticket_repo,
)
from interfaces.api.v1.events import _to_event_response
from interfaces.schemas.generated import (
    Booking,
    BookingCreateRequest,
    BookingListResponse,
    BookingSeat,
    CheckoutResponse,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])
payments_router = APIRouter(prefix="/payments", tags=["payments"])


def _to_booking_response(b: BookingModel) -> Booking:
    return Booking(
        id=b.id,
        eventId=b.event_id,
        event=_to_event_response(b.event) if b.event else None,
        quantity=b.quantity,
        totalPrice=b.total_price,
        status=b.status,
        paymentStatus=b.payment_status,
        seats=[
            BookingSeat(
                id=s.id,
                section=s.section,
                row=s.row,
                seatNumber=s.seat_number,
                price=s.price,
            )
            for s in b.seats
        ],
        expiresAt=b.expires_at,
        confirmedAt=b.confirmed_at,
        cancelledAt=b.cancelled_at,
        paidAt=b.paid_at,
        createdAt=b.created_at,
    )


@router.post("", response_model=Booking)
def create_booking(
    response: Response,
    body: BookingCreateRequest,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    event_repo: EventRepository = Depends(get_event_repo),
) -> Booking:
    booking, created = CreateBooking().execute(
        db, booking_repo, ticket_repo, event_repo, user.id, body
    )
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return _to_booking_response(booking)


@router.get("", response_model=BookingListResponse)
def list_bookings(
    page: int = 1,
    limit: int = 12,
    user=Depends(get_current_user),
    booking_repo: BookingRepository = Depends(get_booking_repo),
) -> BookingListResponse:
    items, total = ListBookings().execute(booking_repo, user.id, page, limit)
    return BookingListResponse(items=[_to_booking_response(b) for b in items], total=total)


@router.get("/{booking_id}", response_model=Booking)
def get_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    booking_repo: BookingRepository = Depends(get_booking_repo),
) -> Booking:
    return _to_booking_response(GetBooking().execute(booking_repo, user.id, booking_id))


@router.delete("/{booking_id}", response_model=Booking)
def cancel_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
) -> Booking:
    return _to_booking_response(
        CancelBooking().execute(db, booking_repo, ticket_repo, user.id, booking_id)
    )


@router.post("/{booking_id}/checkout", response_model=CheckoutResponse)
def checkout_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    stripe_client: StripeClient = Depends(get_stripe_client),
) -> CheckoutResponse:
    return CheckoutBooking().execute(db, booking_repo, stripe_client, user.id, booking_id)


@router.post("/{booking_id}/pay", response_model=Booking)
def pay_booking(
    booking_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    stripe_client: StripeClient = Depends(get_stripe_client),
) -> Booking:
    return _to_booking_response(
        PayBooking(db, booking_repo, ticket_repo, stripe_client).execute(user.id, booking_id)
    )


@payments_router.post("/stripe/webhook", response_model=dict)
async def stripe_webhook(
    request: Request,
    db=Depends(get_db),
    booking_repo: BookingRepository = Depends(get_booking_repo),
    ticket_repo: TicketRepository = Depends(get_ticket_repo),
    stripe_client: StripeClient = Depends(get_stripe_client),
) -> dict:
    payload = await request.body()
    signature = request.headers.get("Stripe-Signature", "")
    result = HandleStripeWebhook(db, booking_repo, ticket_repo, stripe_client).execute(
        payload, signature
    )
    return result if result is not None else {"received": True}
