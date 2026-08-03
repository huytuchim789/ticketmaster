import { events, venueSeatMaps } from "./data";
import {
  BOOKING_STATUS,
  HTTP_STATUS,
  PAYMENT_STATUS,
  TICKET_STATUS,
} from "@/lib/constants";
import type {
  Booking,
  BookingSeat,
  Event,
  Ticket,
  TicketStatus,
  User,
} from "@/types";

function randomUUID(): string {
  return crypto.randomUUID();
}

function hashStr(input: string): number {
  let h = 0;
  for (let i = 0; i < input.length; i++) {
    h = (h * 31 + input.charCodeAt(i)) >>> 0;
  }
  return h;
}

interface CheckoutInfo {
  paymentIntentId: string;
  clientSecret: string;
}

interface DbState {
  users: Map<string, { password: string; user: User }>;
  sessions: Map<string, string>;
  tickets: Map<string, Ticket[]>;
  bookings: Map<string, Booking[]>;
  idempotency: Map<string, { userId: string; bookingId: string }>;
  checkout: Map<string, CheckoutInfo>;
}

const state: DbState = {
  users: new Map(),
  sessions: new Map(),
  tickets: new Map(),
  bookings: new Map(),
  idempotency: new Map(),
  checkout: new Map(),
};

export function resetDb() {
  state.users.clear();
  state.sessions.clear();
  state.tickets.clear();
  state.bookings.clear();
  state.idempotency.clear();
  state.checkout.clear();
}

export function registerUser(name: string, email: string, password: string):
  | { ok: true; token: string; user: User }
  | { ok: false; error: string } {
  const normalized = email.trim().toLowerCase();
  for (const record of state.users.values()) {
    if (record.user.email === normalized) {
      return { ok: false, error: "An account with this email already exists." };
    }
  }
  const user: User = {
    id: randomUUID(),
    name: name.trim(),
    email: normalized,
  };
  state.users.set(user.id, { password, user });
  const token = randomUUID();
  state.sessions.set(token, user.id);
  return { ok: true, token, user };
}

export function loginUser(email: string, password: string):
  | { ok: true; token: string; user: User }
  | { ok: false; error: string } {
  const normalized = email.trim().toLowerCase();
  const record = [...state.users.values()].find(
    (r) => r.user.email === normalized && r.password === password,
  );
  if (!record) {
    return { ok: false, error: "Invalid email or password." };
  }
  const token = randomUUID();
  state.sessions.set(token, record.user.id);
  return { ok: true, token, user: record.user };
}

export function getUserByToken(token: string): User | undefined {
  const userId = state.sessions.get(token);
  if (!userId) return undefined;
  return state.users.get(userId)?.user;
}

const ROW_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

function ticketId(eventId: string, section: string, row: string, seatNumber: string): string {
  return `tck_${hashStr(`${eventId}:${section}:${row}:${seatNumber}`).toString(36)}`;
}

function initialStatus(
  eventId: string,
  eventStatus: Event["status"],
  section: string,
  row: string,
  seatNumber: string,
): TicketStatus {
  if (eventStatus === "sold_out") return TICKET_STATUS.sold;
  const h = hashStr(`${eventId}:${section}:${row}:${seatNumber}`);
  if (h % 13 === 0) return TICKET_STATUS.sold;
  if (h % 17 === 0) return TICKET_STATUS.reserved;
  return TICKET_STATUS.available;
}

function ensureEventTickets(eventId: string): Ticket[] {
  const cached = state.tickets.get(eventId);
  if (cached) return cached;
  const event = events.find((e) => e.id === eventId);
  if (!event) return [];
  const map = venueSeatMaps[event.venueId];
  if (!map) return [];
  const tickets: Ticket[] = [];
  for (const section of map.sections) {
    for (let r = 0; r < section.rows; r++) {
      const row = ROW_LETTERS[r];
      for (let n = 1; n <= section.seatsPerRow; n++) {
        const seatNumber = String(n);
        tickets.push({
          id: ticketId(eventId, section.name, row, seatNumber),
          eventId,
          section: section.name,
          row,
          seatNumber,
          price: section.price,
          status: initialStatus(eventId, event.status, section.name, row, seatNumber),
        });
      }
    }
  }
  state.tickets.set(eventId, tickets);
  return tickets;
}

export function getEventTickets(
  eventId: string,
  section?: string,
): Ticket[] {
  const tickets = ensureEventTickets(eventId);
  if (!section) return tickets;
  return tickets.filter((t) => t.section === section);
}

export function getEventTicket(eventId: string, ticketId: string): Ticket | undefined {
  return ensureEventTickets(eventId).find((t) => t.id === ticketId);
}

function setTicketStatus(eventId: string, seatId: string, status: TicketStatus) {
  const ticket = ensureEventTickets(eventId).find((t) => t.id === seatId);
  if (ticket) ticket.status = status;
}

function userBookings(userId: string): Booking[] {
  return state.bookings.get(userId) ?? [];
}

function findBooking(userId: string, bookingId: string): Booking | undefined {
  return userBookings(userId).find((b) => b.id === bookingId);
}

function expireBooking(booking: Booking) {
  if (
    booking.status === BOOKING_STATUS.reserved &&
    booking.expiresAt &&
    new Date(booking.expiresAt).getTime() <= Date.now()
  ) {
    booking.status = BOOKING_STATUS.expired;
    booking.cancelledAt = new Date().toISOString();
    for (const seat of booking.seats) {
      setTicketStatus(booking.eventId, seat.id, TICKET_STATUS.available);
    }
  }
}

export function getEvent(eventId: string): Event | undefined {
  return events.find((e) => e.id === eventId);
}

export type ReserveResult =
  | { ok: true; status: typeof HTTP_STATUS.OK | typeof HTTP_STATUS.CREATED; booking: Booking }
  | { ok: false; status: number; error: string };

export function reserveSeats(
  userId: string,
  payload: { eventId: string; seatIds: string[]; idempotencyKey: string },
): ReserveResult {
  const event = getEvent(payload.eventId);
  if (!event) {
    return {
      ok: false,
      status: HTTP_STATUS.NOT_FOUND,
      error: "Event not found.",
    };
  }

  const existingKey = state.idempotency.get(payload.idempotencyKey);
  if (existingKey && existingKey.userId === userId) {
    const booking = findBooking(userId, existingKey.bookingId);
    if (booking) return { ok: true, status: HTTP_STATUS.OK, booking };
  }

  const active = userBookings(userId).find(
    (b) =>
      b.eventId === event.id &&
      (b.status === BOOKING_STATUS.reserved ||
        b.status === BOOKING_STATUS.confirmed),
  );
  if (active) {
    return {
      ok: false,
      status: HTTP_STATUS.CONFLICT,
      error: "You already have an active booking for this event.",
    };
  }

  const seats: BookingSeat[] = [];
  for (const seatId of payload.seatIds) {
    const ticket = getEventTicket(event.id, seatId);
    if (!ticket) {
      return {
        ok: false,
        status: HTTP_STATUS.BAD_REQUEST,
        error: "One or more seats are invalid.",
      };
    }
    if (ticket.status !== TICKET_STATUS.available) {
      return {
        ok: false,
        status: HTTP_STATUS.CONFLICT,
        error: "One or more seats are no longer available.",
      };
    }
    seats.push({
      id: ticket.id,
      section: ticket.section,
      row: ticket.row,
      seatNumber: ticket.seatNumber,
      price: ticket.price,
    });
  }

  for (const seat of seats) {
    setTicketStatus(event.id, seat.id, TICKET_STATUS.reserved);
  }

  const now = new Date().toISOString();
  const booking: Booking = {
    id: randomUUID(),
    eventId: event.id,
    quantity: seats.length,
    totalPrice: seats.reduce((sum, s) => sum + s.price, 0),
    status: BOOKING_STATUS.reserved,
    paymentStatus: PAYMENT_STATUS.unpaid,
    seats,
    expiresAt: new Date(Date.now() + 15 * 60 * 1000).toISOString(),
    createdAt: now,
  };
  const list = userBookings(userId);
  list.push(booking);
  state.bookings.set(userId, list);
  state.idempotency.set(payload.idempotencyKey, { userId, bookingId: booking.id });
  return { ok: true, status: HTTP_STATUS.CREATED, booking };
}

export type CheckoutResult =
  | { ok: true; status: typeof HTTP_STATUS.OK; paymentIntentId: string; clientSecret: string }
  | { ok: false; status: number; error: string };

export function checkoutBooking(userId: string, bookingId: string): CheckoutResult {
  const booking = findBooking(userId, bookingId);
  if (!booking) {
    return {
      ok: false,
      status: HTTP_STATUS.NOT_FOUND,
      error: "Booking not found.",
    };
  }
  expireBooking(booking);
  if (booking.status !== BOOKING_STATUS.reserved) {
    return {
      ok: false,
      status: HTTP_STATUS.CONFLICT,
      error: `Booking is ${booking.status} and cannot be checked out.`,
    };
  }
  let info = state.checkout.get(bookingId);
  if (!info) {
    const pi = `pi_mock_${bookingId.slice(0, 8)}`;
    info = {
      paymentIntentId: pi,
      clientSecret: `${pi}_secret_${hashStr(bookingId).toString(36)}`,
    };
    state.checkout.set(bookingId, info);
  }
  return { ok: true, status: HTTP_STATUS.OK, ...info };
}

export type PayResult =
  | { ok: true; status: typeof HTTP_STATUS.OK; booking: Booking }
  | { ok: false; status: number; error: string };

export function payBooking(userId: string, bookingId: string): PayResult {
  const booking = findBooking(userId, bookingId);
  if (!booking) {
    return {
      ok: false,
      status: HTTP_STATUS.NOT_FOUND,
      error: "Booking not found.",
    };
  }
  expireBooking(booking);
  if (booking.status !== BOOKING_STATUS.reserved) {
    return {
      ok: false,
      status: HTTP_STATUS.CONFLICT,
      error: `Booking is ${booking.status} and cannot be paid.`,
    };
  }
  const now = new Date().toISOString();
  booking.status = BOOKING_STATUS.confirmed;
  booking.paymentStatus = PAYMENT_STATUS.paid;
  booking.confirmedAt = now;
  booking.paidAt = now;
  booking.expiresAt = null;
  for (const seat of booking.seats) {
    setTicketStatus(booking.eventId, seat.id, TICKET_STATUS.sold);
  }
  return { ok: true, status: HTTP_STATUS.OK, booking };
}

export function listUserBookings(userId: string): Booking[] {
  const list = userBookings(userId);
  list.forEach(expireBooking);
  return [...list].sort(
    (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
  );
}

export type CancelResult =
  | { ok: true; status: typeof HTTP_STATUS.OK; booking: Booking }
  | { ok: false; status: number; error: string };

export function cancelBooking(userId: string, bookingId: string): CancelResult {
  const booking = findBooking(userId, bookingId);
  if (!booking) {
    return {
      ok: false,
      status: HTTP_STATUS.NOT_FOUND,
      error: "Booking not found.",
    };
  }
  expireBooking(booking);
  if (
    booking.status !== BOOKING_STATUS.reserved &&
    booking.status !== BOOKING_STATUS.expired
  ) {
    return {
      ok: false,
      status: HTTP_STATUS.CONFLICT,
      error: `Booking is ${booking.status} and cannot be cancelled.`,
    };
  }
  const now = new Date().toISOString();
  booking.status = BOOKING_STATUS.cancelled;
  booking.cancelledAt = now;
  booking.expiresAt = null;
  for (const seat of booking.seats) {
    setTicketStatus(booking.eventId, seat.id, TICKET_STATUS.available);
  }
  return { ok: true, status: HTTP_STATUS.OK, booking };
}

export function getUserBooking(userId: string, bookingId: string): Booking | undefined {
  const booking = findBooking(userId, bookingId);
  if (!booking) return undefined;
  expireBooking(booking);
  return booking;
}
