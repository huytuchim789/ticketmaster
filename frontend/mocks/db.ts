import type { Booking, Seat, SeatStatus, User } from "@/types";
import { events } from "./data";

function randomUUID(): string {
  return crypto.randomUUID();
}

export const HOLD_DURATION_MS = 10 * 60 * 1000;

const SECTIONS: Record<string, number> = {
  A: 10,
  B: 10,
  C: 6,
};

const PRICES: Record<string, number> = {
  A: 1500000,
  B: 900000,
  C: 500000,
};

function generateSeats(eventId: string): Seat[] {
  const seats: Seat[] = [];
  for (const [section, rows] of Object.entries(SECTIONS)) {
    for (let rowNum = 1; rowNum <= rows; rowNum++) {
      const row = String.fromCharCode(64 + rowNum);
      for (let seat = 1; seat <= 12; seat++) {
        seats.push({
          id: randomUUID(),
          section,
          row,
          seatNumber: String(seat),
          price: PRICES[section],
          status: "available",
          holdExpiresAt: null,
        });
      }
    }
  }
  return seats;
}

interface DbState {
  seats: Map<string, Seat[]>;
  bookings: Map<string, Booking>;
  users: Map<string, { password: string; user: User }>;
  sessions: Map<string, string>;
}

const state: DbState = {
  seats: new Map(),
  bookings: new Map(),
  users: new Map(),
  sessions: new Map(),
};

for (const event of events) {
  state.seats.set(event.id, generateSeats(event.id));
}

export function resetDb() {
  state.seats.clear();
  state.bookings.clear();
  state.users.clear();
  state.sessions.clear();
  for (const event of events) {
    state.seats.set(event.id, generateSeats(event.id));
  }
}

export function getSeats(eventId: string): Seat[] {
  return state.seats.get(eventId) ?? [];
}

export function getSeat(eventId: string, seatId: string): Seat | undefined {
  return getSeats(eventId).find((s) => s.id === seatId);
}

function isHoldExpired(seat: Seat): boolean {
  return (
    seat.status === "reserved" &&
    seat.holdExpiresAt !== null &&
    seat.holdExpiresAt !== undefined &&
    new Date(seat.holdExpiresAt).getTime() < Date.now()
  );
}

export function getSeatStatus(seat: Seat): SeatStatus {
  return isHoldExpired(seat) ? "available" : seat.status;
}

export function reserveSeats(eventId: string, seatIds: string[]) {
  const seats = getSeats(eventId);
  for (const seat of seats) {
    if (seatIds.includes(seat.id) && getSeatStatus(seat) !== "available") {
      return { ok: false as const, error: "One or more seats are no longer available." };
    }
  }

  const now = new Date();
  const holdExpiresAt = new Date(now.getTime() + HOLD_DURATION_MS).toISOString();
  const reserved: Seat[] = [];

  for (const seat of seats) {
    if (seatIds.includes(seat.id)) {
      seat.status = "reserved";
      seat.holdExpiresAt = holdExpiresAt;
      reserved.push({ ...seat });
    }
  }

  const booking: Booking = {
    id: randomUUID(),
    eventId,
    customerName: "",
    customerEmail: "",
    seats: reserved,
    totalPrice: reserved.reduce((sum, s) => sum + s.price, 0),
    status: "pending",
    holdExpiresAt,
    createdAt: now.toISOString(),
  };
  state.bookings.set(booking.id, booking);
  return { ok: true as const, booking };
}

export function getBooking(bookingId: string): Booking | undefined {
  const booking = state.bookings.get(bookingId);
  if (!booking) return undefined;
  return refreshBookingStatus(booking);
}

function refreshBookingStatus(booking: Booking): Booking {
  if (
    booking.status === "pending" &&
    booking.holdExpiresAt !== null &&
    new Date(booking.holdExpiresAt).getTime() < Date.now()
  ) {
    releaseBooking(booking);
  }
  return booking;
}

export function confirmBooking(bookingId: string):
  | { ok: true; booking: Booking }
  | { ok: false; error: string } {
  const booking = state.bookings.get(bookingId);
  if (!booking) return { ok: false, error: "Booking not found." };
  if (booking.status !== "pending") {
    return { ok: false, error: `Booking is already ${booking.status}.` };
  }

  booking.status = "confirmed";
  booking.holdExpiresAt = null;
  for (const seat of booking.seats) {
    const stored = getSeat(booking.eventId, seat.id);
    if (stored) stored.status = "booked";
  }
  return { ok: true, booking };
}

export function cancelBooking(bookingId: string):
  | { ok: true; booking: Booking }
  | { ok: false; error: string } {
  const booking = state.bookings.get(bookingId);
  if (!booking) return { ok: false, error: "Booking not found." };
  if (booking.status === "confirmed") {
    return { ok: false, error: "A confirmed booking cannot be cancelled." };
  }
  releaseBooking(booking);
  return { ok: true, booking };
}

function releaseBooking(booking: Booking) {
  booking.status = "cancelled";
  booking.holdExpiresAt = null;
  for (const seat of booking.seats) {
    const stored = getSeat(booking.eventId, seat.id);
    if (stored) {
      stored.status = "available";
      stored.holdExpiresAt = null;
    }
  }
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
