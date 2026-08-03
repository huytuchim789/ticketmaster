import { HttpResponse } from "msw";
import {
  cancelBooking,
  checkoutBooking,
  getUserBooking,
  getUserByToken,
  listUserBookings,
  payBooking,
  reserveSeats,
} from "../db";
import { http } from "./http";
import { HTTP_STATUS } from "@/lib/constants";

function extractBearerToken(request: Request): string | undefined {
  const header = request.headers.get("authorization");
  if (!header?.startsWith("Bearer ")) return undefined;
  return header.slice("Bearer ".length);
}

export const bookingsHandlers = [
  http.get("/bookings", ({ request }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    const items = listUserBookings(user.id);
    return HttpResponse.json({ items, total: items.length });
  }),

  http.post("/bookings", async ({ request }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }

    const body = (await request.json()) as {
      eventId?: string;
      seatIds?: string[];
      idempotencyKey?: string;
    };
    if (!body.eventId || !Array.isArray(body.seatIds) || !body.idempotencyKey) {
      return HttpResponse.json(
        { detail: "eventId, seatIds and idempotencyKey are required." },
        { status: HTTP_STATUS.BAD_REQUEST },
      );
    }

    const result = reserveSeats(user.id, {
      eventId: body.eventId,
      seatIds: body.seatIds,
      idempotencyKey: body.idempotencyKey,
    });
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: result.status });
    }
    return HttpResponse.json(result.booking, { status: result.status });
  }),

  http.get("/bookings/{bookingId}", ({ request, params }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    const booking = getUserBooking(user.id, params.bookingId);
    if (!booking) {
      return HttpResponse.json({ detail: "Booking not found." }, { status: HTTP_STATUS.NOT_FOUND });
    }
    return HttpResponse.json(booking);
  }),

  http.post("/bookings/{bookingId}/checkout", ({ request, params }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    const result = checkoutBooking(user.id, params.bookingId);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: result.status });
    }
    return HttpResponse.json({
      paymentIntentId: result.paymentIntentId,
      clientSecret: result.clientSecret,
    });
  }),

  http.post("/bookings/{bookingId}/pay", ({ request, params }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    const result = payBooking(user.id, params.bookingId);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: result.status });
    }
    return HttpResponse.json(result.booking);
  }),

  http.delete("/bookings/{bookingId}", ({ request, params }) => {
    const token = extractBearerToken(request);
    const user = token ? getUserByToken(token) : undefined;
    if (!user) {
      return HttpResponse.json({ detail: "Not authenticated." }, { status: HTTP_STATUS.UNAUTHORIZED });
    }
    const result = cancelBooking(user.id, params.bookingId);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: result.status });
    }
    return HttpResponse.json(result.booking);
  }),
];
