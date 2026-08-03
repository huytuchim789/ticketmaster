import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";

import {
  cancelBooking,
  checkoutBooking,
  createBooking,
  getErrorStatus,
  listBookings,
  listEventTickets,
  payBooking,
  setAuthToken,
} from "@/lib/api";
import { BOOKING_STATUS, HTTP_STATUS, PAYMENT_STATUS } from "@/lib/constants";
import { events } from "@/mocks/data";
import {
  registerUser,
  resetDb,
} from "@/mocks/db";
import { getServer } from "@/mocks/node";

describe("api client (mock server)", () => {
  beforeAll(() => {
    getServer();
  });

  beforeEach(() => {
    resetDb();
    setAuthToken(null);
  });

  afterAll(() => {
    getServer().close();
  });

  it("lists tickets for an event", async () => {
    const res = await listEventTickets(events[0].id);
    expect(res.items.length).toBeGreaterThan(0);
    expect(res.total).toBe(res.items.length);
    expect(res.items[0].eventId).toBe(events[0].id);
  });

  it("requires authentication to create a booking", async () => {
    await expect(
      createBooking({
        eventId: events[0].id,
        seatIds: ["x"],
        idempotencyKey: "key-1",
      }),
    ).rejects.toMatchObject({});
  });

  it("creates, checks out and pays a booking", async () => {
    const reg = registerUser("tuan", "tuan@example.com", "password123");
    if (!reg.ok) throw new Error("register failed");
    setAuthToken(reg.token);

    const tickets = await listEventTickets(events[0].id);
    const seatIds = tickets.items
      .filter((t) => t.status === "available")
      .slice(0, 2)
      .map((t) => t.id);

    const booking = await createBooking({
      eventId: events[0].id,
      seatIds,
      idempotencyKey: "key-1",
    });
    expect(booking.status).toBe(BOOKING_STATUS.reserved);
    expect(booking.quantity).toBe(2);

    const checkout = await checkoutBooking(booking.id);
    expect(checkout.paymentIntentId).toMatch(/^pi_/);
    expect(checkout.clientSecret).toContain(checkout.paymentIntentId);

    const paid = await payBooking(booking.id);
    expect(paid.status).toBe(BOOKING_STATUS.confirmed);
    expect(paid.paymentStatus).toBe(PAYMENT_STATUS.paid);

    const { items } = await listBookings();
    expect(items).toHaveLength(1);
    expect(items[0].id).toBe(booking.id);
  });

  it("surfaces conflict status on oversell", async () => {
    const reg = registerUser("owner", "owner@example.com", "password123");
    if (!reg.ok) throw new Error("register failed");
    setAuthToken(reg.token);

    const tickets = await listEventTickets(events[0].id);
    const seatIds = tickets.items
      .filter((t) => t.status === "available")
      .slice(0, 1)
      .map((t) => t.id);

    await createBooking({
      eventId: events[0].id,
      seatIds,
      idempotencyKey: "key-1",
    });

    const reg2 = registerUser("other", "other@example.com", "password123");
    if (!reg2.ok) throw new Error("register failed");
    setAuthToken(reg2.token);

    const conflict = await createBooking({
      eventId: events[0].id,
      seatIds,
      idempotencyKey: "key-2",
    }).catch((err: unknown) => err);
    expect(getErrorStatus(conflict)).toBe(HTTP_STATUS.CONFLICT);
  });

  it("replays an existing booking for the same idempotency key", async () => {
    const reg = registerUser("tuan", "tuan@example.com", "password123");
    if (!reg.ok) throw new Error("register failed");
    setAuthToken(reg.token);

    const tickets = await listEventTickets(events[0].id);
    const seatIds = tickets.items
      .filter((t) => t.status === "available")
      .slice(0, 1)
      .map((t) => t.id);
    const payload = { eventId: events[0].id, seatIds, idempotencyKey: "same" };

    const first = await createBooking(payload);
    const second = await createBooking(payload);
    expect(second.id).toBe(first.id);
  });

  it("cancels a reservation and returns the cancelled booking", async () => {
    const reg = registerUser("tuan", "tuan@example.com", "password123");
    if (!reg.ok) throw new Error("register failed");
    setAuthToken(reg.token);

    const tickets = await listEventTickets(events[0].id);
    const seatIds = tickets.items
      .filter((t) => t.status === "available")
      .slice(0, 1)
      .map((t) => t.id);
    const booking = await createBooking({
      eventId: events[0].id,
      seatIds,
      idempotencyKey: "cancel-key",
    });

    const cancelled = await cancelBooking(booking.id);
    expect(cancelled.status).toBe(BOOKING_STATUS.cancelled);
    expect(cancelled.cancelledAt).toBeTruthy();

    const { items } = await listBookings();
    expect(items.find((b) => b.id === booking.id)?.status).toBe(
      BOOKING_STATUS.cancelled,
    );
  });

  it("rejects cancelling a confirmed booking", async () => {
    const reg = registerUser("tuan", "tuan@example.com", "password123");
    if (!reg.ok) throw new Error("register failed");
    setAuthToken(reg.token);

    const tickets = await listEventTickets(events[0].id);
    const seatIds = tickets.items
      .filter((t) => t.status === "available")
      .slice(0, 1)
      .map((t) => t.id);
    const booking = await createBooking({
      eventId: events[0].id,
      seatIds,
      idempotencyKey: "cancel-confirmed",
    });
    await payBooking(booking.id);

    const error = await cancelBooking(booking.id).catch((err: unknown) => err);
    expect(getErrorStatus(error)).toBe(HTTP_STATUS.CONFLICT);
  });
});
