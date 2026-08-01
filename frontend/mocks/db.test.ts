import { beforeEach, describe, expect, it } from "vitest";
import {
  cancelBooking,
  confirmBooking,
  getBooking,
  getSeatStatus,
  getSeats,
  resetDb,
  reserveSeats,
} from "./db";

const EVENT_ID = "e0000000-0000-0000-0000-000000000001";

describe("mock db booking flow", () => {
  let seatId: string;
  let secondSeatId: string;

  beforeEach(() => {
    resetDb();
    const seats = getSeats(EVENT_ID);
    expect(seats.length).toBeGreaterThan(0);
    seatId = seats[0].id;
    secondSeatId = seats[1].id;
  });

  it("starts with available seats", () => {
    const seats = getSeats(EVENT_ID);
    expect(seats.every((s) => s.status === "available")).toBe(true);
  });

  it("reserves seats and computes total price", () => {
    const result = reserveSeats(EVENT_ID, [seatId]);
    expect(result.ok).toBe(true);
    if (!result.ok) return;

    expect(result.booking.status).toBe("pending");
    expect(result.booking.seats).toHaveLength(1);
    expect(result.booking.totalPrice).toBe(result.booking.seats[0].price);

    expect(getSeatStatus(getSeats(EVENT_ID).find((s) => s.id === seatId)!)).toBe(
      "reserved",
    );
  });

  it("blocks double-booking of the same seat", () => {
    reserveSeats(EVENT_ID, [seatId]);
    const second = reserveSeats(EVENT_ID, [seatId]);
    expect(second.ok).toBe(false);
  });

  it("confirms a booking and marks seats as booked", () => {
    const { booking } = reserveSeats(EVENT_ID, [seatId]);
    if (!booking) return;

    const confirmed = confirmBooking(booking.id);
    expect(confirmed.ok).toBe(true);
    if (!confirmed.ok) return;
    expect(confirmed.booking.status).toBe("confirmed");
    expect(getSeatStatus(getSeats(EVENT_ID).find((s) => s.id === seatId)!)).toBe(
      "booked",
    );
  });

  it("cannot confirm a booking twice", () => {
    const { booking } = reserveSeats(EVENT_ID, [seatId]);
    if (!booking) return;

    confirmBooking(booking.id);
    const again = confirmBooking(booking.id);
    expect(again.ok).toBe(false);
  });

  it("cancels a booking and releases the seat", () => {
    const { booking } = reserveSeats(EVENT_ID, [seatId]);
    if (!booking) return;

    const cancelled = cancelBooking(booking.id);
    expect(cancelled.ok).toBe(true);
    if (!cancelled.ok) return;
    expect(cancelled.booking.status).toBe("cancelled");
    expect(getSeatStatus(getSeats(EVENT_ID).find((s) => s.id === seatId)!)).toBe(
      "available",
    );
  });

  it("cannot cancel an already confirmed booking", () => {
    const { booking } = reserveSeats(EVENT_ID, [seatId]);
    if (!booking) return;

    confirmBooking(booking.id);
    const cancelled = cancelBooking(booking.id);
    expect(cancelled.ok).toBe(false);
  });

  it("reserving two seats then confirming keeps both booked", () => {
    const result = reserveSeats(EVENT_ID, [seatId, secondSeatId]);
    expect(result.ok).toBe(true);
    if (!result.ok) return;

    expect(result.booking.seats).toHaveLength(2);
    const confirmed = confirmBooking(result.booking.id);
    expect(confirmed.ok).toBe(true);
    if (!confirmed.ok) return;
    expect(confirmed.booking.totalPrice).toBe(
      confirmed.booking.seats.reduce((sum, s) => sum + s.price, 0),
    );
  });

  it("returns the booking via getBooking", () => {
    const { booking } = reserveSeats(EVENT_ID, [seatId]);
    if (!booking) return;
    expect(getBooking(booking.id)?.id).toBe(booking.id);
    expect(getBooking("nonexistent")).toBeUndefined();
  });
});
