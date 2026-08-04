from __future__ import annotations

from domain.entities import Booking, Event, Performer, Ticket, User, Venue
from infrastructure.database.models import Booking as BookingModel
from infrastructure.database.models import Event as EventModel
from infrastructure.database.models import Performer as PerformerModel
from infrastructure.database.models import Ticket as TicketModel
from infrastructure.database.models import User as UserModel
from infrastructure.database.models import Venue as VenueModel


def user_to_domain(user: UserModel) -> User:
    return User(
        id=user.id,
        email=user.email,
        name=user.name,
        password_hash=user.password_hash,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def venue_to_domain(venue: VenueModel) -> Venue:
    return Venue(
        id=venue.id,
        name=venue.name,
        address=venue.address,
        city=venue.city,
        state=venue.state,
        capacity=venue.capacity,
        seat_map=venue.seat_map,
        created_at=venue.created_at,
        updated_at=venue.updated_at,
    )


def performer_to_domain(performer: PerformerModel) -> Performer:
    return Performer(
        id=performer.id,
        name=performer.name,
        genre=performer.genre,
        description=performer.description,
        created_at=performer.created_at,
        updated_at=performer.updated_at,
    )


def ticket_to_domain(ticket: TicketModel) -> Ticket:
    return Ticket(
        id=ticket.id,
        event_id=ticket.event_id,
        section=ticket.section,
        row=ticket.row,
        seat_number=ticket.seat_number,
        price=ticket.price,
        status=ticket.status,
        expires_at=ticket.expires_at,
        booking_id=ticket.booking_id,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


def event_to_domain(event: EventModel) -> Event:
    return Event(
        id=event.id,
        venue_id=event.venue_id,
        name=event.name,
        description=event.description,
        start_date=event.start_date,
        end_date=event.end_date,
        status=event.status,
        created_at=event.created_at,
        updated_at=event.updated_at,
        venue=venue_to_domain(event.venue) if event.venue is not None else None,
        performers=[performer_to_domain(p) for p in event.performers],
    )


def booking_to_domain(booking: BookingModel) -> Booking:
    return Booking(
        id=booking.id,
        user_id=booking.user_id,
        event_id=booking.event_id,
        quantity=booking.quantity,
        total_price=booking.total_price,
        status=booking.status,
        payment_status=booking.payment_status,
        payment_ref=booking.payment_ref,
        payment_meta=booking.payment_meta,
        idempotency_key=booking.idempotency_key,
        expires_at=booking.expires_at,
        confirmed_at=booking.confirmed_at,
        cancelled_at=booking.cancelled_at,
        paid_at=booking.paid_at,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
        event=event_to_domain(booking.event) if booking.event is not None else None,
        seats=[ticket_to_domain(s) for s in booking.seats],
    )
