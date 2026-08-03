import { beforeEach, describe, expect, it } from "vitest";
import { events } from "./data";
import {
  cancelBooking,
  checkoutBooking,
  getEventTickets,
  getUserByToken,
  getUserBooking,
  listUserBookings,
  loginUser,
  payBooking,
  registerUser,
  reserveSeats,
  resetDb,
} from "./db";
import {
  BOOKING_STATUS,
  HTTP_STATUS,
  PAYMENT_STATUS,
  TICKET_STATUS,
} from "@/lib/constants";

describe("mock db auth", () => {
  beforeEach(() => {
    resetDb();
  });

  it("registers a new user and returns a session token", () => {
    const result = registerUser("Tuan", "tuan@example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;

    expect(result.token).toBeTruthy();
    expect(result.user.email).toBe("tuan@example.com");
    expect(getUserByToken(result.token)?.name).toBe("Tuan");
  });

  it("rejects a duplicate email on register", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const second = registerUser("Other", "tuan@example.com", "password123");
    expect(second.ok).toBe(false);
  });

  it("normalizes the email to lowercase", () => {
    const result = registerUser("Tuan", "Tuan@Example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.user.email).toBe("tuan@example.com");
  });

  it("logs in with correct credentials", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const result = loginUser("tuan@example.com", "password123");
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.user.email).toBe("tuan@example.com");
  });

  it("rejects login with wrong password", () => {
    registerUser("Tuan", "tuan@example.com", "password123");
    const result = loginUser("tuan@example.com", "wrongpass");
    expect(result.ok).toBe(false);
  });

  it("rejects login for an unknown email", () => {
    const result = loginUser("nobody@example.com", "password123");
    expect(result.ok).toBe(false);
  });

  it("returns undefined for an invalid token", () => {
    expect(getUserByToken("not-a-real-token")).toBeUndefined();
  });
});

function createUser(name: string): string {
  const result = registerUser(name, `${name}@example.com`, "password123");
  if (!result.ok) throw new Error("register failed");
  return result.user.id;
}

function availableSeats(eventId: string, count: number): string[] {
  return getEventTickets(eventId)
    .filter((t) => t.status === TICKET_STATUS.available)
    .slice(0, count)
    .map((t) => t.id);
}

describe("mock db tickets", () => {
  beforeEach(() => {
    resetDb();
  });

  it("generates deterministic tickets for an event", () => {
    const eventId = events[0].id;
    const tickets = getEventTickets(eventId);
    expect(tickets.length).toBeGreaterThan(0);
    expect(tickets.every((t) => t.eventId === eventId)).toBe(true);
    expect(tickets[0].price).toBeGreaterThan(0);
  });

  it("filters tickets by section", () => {
    const eventId = events[0].id;
    const section = getEventTickets(eventId)[0].section;
    const filtered = getEventTickets(eventId, section);
    expect(filtered.length).toBeGreaterThan(0);
    expect(filtered.every((t) => t.section === section)).toBe(true);
  });
});

describe("mock db reserve", () => {
  beforeEach(() => {
    resetDb();
  });

  it("reserves available seats and marks them reserved", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const seatIds = availableSeats(eventId, 2);

    const result = reserveSeats(userId, {
      eventId,
      seatIds,
      idempotencyKey: "key-1",
    });

    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.CREATED);
    expect(result.booking.quantity).toBe(2);
    expect(result.booking.status).toBe(BOOKING_STATUS.reserved);
    expect(result.booking.paymentStatus).toBe(PAYMENT_STATUS.unpaid);
    expect(result.booking.totalPrice).toBe(
      result.booking.seats.reduce((s, x) => s + x.price, 0),
    );

    const statuses = getEventTickets(eventId)
      .filter((t) => seatIds.includes(t.id))
      .map((t) => t.status);
    expect(statuses.every((s) => s === TICKET_STATUS.reserved)).toBe(true);
  });

  it("replays the same booking for the same idempotency key", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const seatIds = availableSeats(eventId, 1);

    const first = reserveSeats(userId, {
      eventId,
      seatIds,
      idempotencyKey: "same-key",
    });
    const second = reserveSeats(userId, {
      eventId,
      seatIds,
      idempotencyKey: "same-key",
    });

    expect(first.ok && second.ok).toBe(true);
    if (!first.ok || !second.ok) return;
    expect(second.status).toBe(HTTP_STATUS.OK);
    expect(second.booking.id).toBe(first.booking.id);
  });

  it("rejects a second active booking for the same event", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const seats = availableSeats(eventId, 2);
    const first = reserveSeats(userId, {
      eventId,
      seatIds: seats.slice(0, 1),
      idempotencyKey: "key-1",
    });
    expect(first.ok).toBe(true);

    const second = reserveSeats(userId, {
      eventId,
      seatIds: seats.slice(1, 2),
      idempotencyKey: "key-2",
    });
    expect(second.ok).toBe(false);
    if (second.ok) return;
    expect(second.status).toBe(HTTP_STATUS.CONFLICT);
  });

  it("rejects seats that are already taken (oversell)", () => {
    const ownerId = createUser("owner");
    const otherId = createUser("other");
    const eventId = events[0].id;
    const seats = availableSeats(eventId, 1);

    reserveSeats(ownerId, { eventId, seatIds: seats, idempotencyKey: "key-1" });
    const result = reserveSeats(otherId, {
      eventId,
      seatIds: seats,
      idempotencyKey: "key-2",
    });

    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.CONFLICT);
  });

  it("returns 404 for an unknown event", () => {
    const userId = createUser("tuan");
    const result = reserveSeats(userId, {
      eventId: "missing",
      seatIds: ["x"],
      idempotencyKey: "key-1",
    });
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.NOT_FOUND);
  });

  it("returns 400 for an invalid seat", () => {
    const userId = createUser("tuan");
    const result = reserveSeats(userId, {
      eventId: events[0].id,
      seatIds: ["not-a-seat"],
      idempotencyKey: "key-1",
    });
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.BAD_REQUEST);
  });
});

describe("mock db checkout and pay", () => {
  beforeEach(() => {
    resetDb();
  });

  function reservedBooking(userId: string) {
    const eventId = events[0].id;
    const seatIds = availableSeats(eventId, 1);
    const result = reserveSeats(userId, {
      eventId,
      seatIds,
      idempotencyKey: "key-1",
    });
    if (!result.ok) throw new Error("reserve failed");
    return result.booking;
  }

  it("creates a payment intent and reuses it on later checkouts", () => {
    const userId = createUser("tuan");
    const booking = reservedBooking(userId);

    const first = checkoutBooking(userId, booking.id);
    expect(first.ok).toBe(true);
    if (!first.ok) return;
    expect(first.paymentIntentId).toMatch(/^pi_/);
    expect(first.clientSecret).toContain(first.paymentIntentId);

    const second = checkoutBooking(userId, booking.id);
    expect(second.ok).toBe(true);
    if (!second.ok) return;
    expect(second.paymentIntentId).toBe(first.paymentIntentId);
  });

  it("confirms the booking on pay and marks seats sold", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const booking = reservedBooking(userId);

    const result = payBooking(userId, booking.id);
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.booking.status).toBe(BOOKING_STATUS.confirmed);
    expect(result.booking.paymentStatus).toBe(PAYMENT_STATUS.paid);
    expect(result.booking.expiresAt).toBeNull();

    const statuses = getEventTickets(eventId)
      .filter((t) => booking.seats.some((s) => s.id === t.id))
      .map((t) => t.status);
    expect(statuses.every((s) => s === TICKET_STATUS.sold)).toBe(true);
  });

  it("rejects paying an already confirmed booking", () => {
    const userId = createUser("tuan");
    const booking = reservedBooking(userId);
    payBooking(userId, booking.id);

    const result = payBooking(userId, booking.id);
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.CONFLICT);
  });

  it("returns 404 for an unknown booking", () => {
    const userId = createUser("tuan");
    const result = payBooking(userId, "missing");
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.NOT_FOUND);
  });
});

describe("mock db cancel", () => {
  beforeEach(() => {
    resetDb();
  });

  function reservedBooking(userId: string) {
    const eventId = events[0].id;
    const seatIds = availableSeats(eventId, 1);
    const result = reserveSeats(userId, {
      eventId,
      seatIds,
      idempotencyKey: "key-1",
    });
    if (!result.ok) throw new Error("reserve failed");
    return result.booking;
  }

  it("cancels a reservation and releases the seats", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const booking = reservedBooking(userId);

    const result = cancelBooking(userId, booking.id);
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.booking.status).toBe(BOOKING_STATUS.cancelled);
    expect(result.booking.cancelledAt).toBeTruthy();
    expect(result.booking.expiresAt).toBeNull();

    const statuses = getEventTickets(eventId)
      .filter((t) => booking.seats.some((s) => s.id === t.id))
      .map((t) => t.status);
    expect(statuses.every((s) => s === TICKET_STATUS.available)).toBe(true);
  });

  it("rejects cancelling a confirmed booking", () => {
    const userId = createUser("tuan");
    const booking = reservedBooking(userId);
    payBooking(userId, booking.id);

    const result = cancelBooking(userId, booking.id);
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.CONFLICT);
  });

  it("returns 404 for an unknown booking", () => {
    const userId = createUser("tuan");
    const result = cancelBooking(userId, "missing");
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.status).toBe(HTTP_STATUS.NOT_FOUND);
  });
});

describe("mock db expiry", () => {
  beforeEach(() => {
    resetDb();
  });

  it("expires a reservation past its deadline and releases the seats", () => {
    const userId = createUser("tuan");
    const eventId = events[0].id;
    const seatId = availableSeats(eventId, 1)[0];
    const result = reserveSeats(userId, {
      eventId,
      seatIds: [seatId],
      idempotencyKey: "key-1",
    });
    if (!result.ok) throw new Error("reserve failed");

    const booking = getUserBooking(userId, result.booking.id);
    if (!booking) throw new Error("missing booking");
    booking.expiresAt = new Date(Date.now() - 1000).toISOString();

    const listed = listUserBookings(userId)[0];
    expect(listed.status).toBe(BOOKING_STATUS.expired);
    expect(
      getEventTickets(eventId).find((t) => t.id === seatId)?.status,
    ).toBe(TICKET_STATUS.available);
  });
});

