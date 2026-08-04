from domain.entities import Booking, Event, Performer, Ticket, User, Venue
from interfaces.schemas.generated import (
    Booking as BookingResponse,
)
from interfaces.schemas.generated import (
    BookingSeat,
    SeatMap,
)
from interfaces.schemas.generated import (
    Event as EventResponse,
)
from interfaces.schemas.generated import (
    Performer as PerformerResponse,
)
from interfaces.schemas.generated import (
    Ticket as TicketResponse,
)
from interfaces.schemas.generated import (
    User as UserResponse,
)
from interfaces.schemas.generated import (
    Venue as VenueResponse,
)


def to_user_response(user: User) -> UserResponse:
    return UserResponse(id=user.id, name=user.name, email=user.email)


def to_venue_response(venue: Venue) -> VenueResponse:
    return VenueResponse(
        id=venue.id,
        name=venue.name,
        address=venue.address,
        city=venue.city,
        state=venue.state,
        capacity=venue.capacity,
        seatMap=SeatMap(**venue.seat_map) if venue.seat_map else None,
    )


def to_performer_response(performer: Performer) -> PerformerResponse:
    return PerformerResponse(
        id=performer.id,
        name=performer.name,
        genre=performer.genre,
        description=performer.description,
    )


def to_event_response(event: Event) -> EventResponse:
    return EventResponse(
        id=event.id,
        venueId=event.venue_id,
        name=event.name,
        description=event.description,
        startDate=event.start_date,
        endDate=event.end_date,
        status=event.status,
        venue=to_venue_response(event.venue) if event.venue else None,
        performers=[to_performer_response(p) for p in event.performers],
    )


def to_ticket_response(ticket: Ticket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        eventId=ticket.event_id,
        section=ticket.section,
        row=ticket.row,
        seatNumber=ticket.seat_number,
        price=ticket.price,
        status=ticket.status,
    )


def to_booking_response(booking: Booking) -> BookingResponse:
    return BookingResponse(
        id=booking.id,
        eventId=booking.event_id,
        event=to_event_response(booking.event) if booking.event else None,
        quantity=booking.quantity,
        totalPrice=booking.total_price,
        status=booking.status,
        paymentStatus=booking.payment_status,
        seats=[
            BookingSeat(
                id=s.id,
                section=s.section,
                row=s.row,
                seatNumber=s.seat_number,
                price=s.price,
            )
            for s in booking.seats
        ],
        expiresAt=booking.expires_at,
        confirmedAt=booking.confirmed_at,
        cancelledAt=booking.cancelled_at,
        paidAt=booking.paid_at,
        createdAt=booking.created_at,
    )
