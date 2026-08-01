import { HttpResponse } from "msw";
import { createOpenApiHttp } from "openapi-msw";
import type { paths } from "@/types";
import { events } from "./data";
import {
  cancelBooking,
  confirmBooking,
  getBooking,
  getSeatStatus,
  getSeats,
  reserveSeats,
} from "./db";

const http = createOpenApiHttp<paths>({ baseUrl: "*/api/v1" });

export const handlers = [
  http.get("/events", ({ query }) => {
    const search = query.get("search")?.toLowerCase() ?? "";
    const genre = query.get("genre")?.toLowerCase() ?? "";
    const from = query.get("from") ?? undefined;
    const to = query.get("to") ?? undefined;

    let items = events;

    if (search) {
      items = items.filter(
        (e) =>
          e.name.toLowerCase().includes(search) ||
          e.description.toLowerCase().includes(search) ||
          e.performers.some((p) => p.name.toLowerCase().includes(search)),
      );
    }
    if (genre) {
      items = items.filter((e) =>
        e.performers.some((p) => p.genre.toLowerCase() === genre),
      );
    }
    if (from) {
      items = items.filter((e) => e.startDate >= new Date(from).toISOString());
    }
    if (to) {
      items = items.filter((e) => e.endDate <= new Date(to).toISOString());
    }

    return HttpResponse.json({ items, total: items.length });
  }),

  http.get("/events/{eventId}", ({ params }) => {
    const event = events.find((e) => e.id === params.eventId);
    if (!event) {
      return HttpResponse.json({ detail: "Event not found." }, { status: 404 });
    }
    return HttpResponse.json(event);
  }),

  http.get("/events/{eventId}/seats", ({ params }) => {
    const event = events.find((e) => e.id === params.eventId);
    if (!event) {
      return HttpResponse.json({ detail: "Event not found." }, { status: 404 });
    }
    const seats = getSeats(params.eventId).map((seat) => ({
      ...seat,
      status: getSeatStatus(seat),
      holdExpiresAt:
        getSeatStatus(seat) === "available" ? null : seat.holdExpiresAt,
    }));
    return HttpResponse.json({ eventId: params.eventId, seats });
  }),

  http.post("/events/{eventId}/reservations", async ({ request, params }) => {
    const event = events.find((e) => e.id === params.eventId);
    if (!event) {
      return HttpResponse.json({ detail: "Event not found." }, { status: 404 });
    }

    const body = await request.json();
    if (!body || !Array.isArray(body.seatIds) || body.seatIds.length === 0) {
      return HttpResponse.json(
        { detail: "At least one seat must be selected." },
        { status: 400 },
      );
    }

    const result = reserveSeats(params.eventId, body.seatIds);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: 409 });
    }
    return HttpResponse.json(result.booking);
  }),

  http.get("/bookings/{bookingId}", ({ params }) => {
    const booking = getBooking(params.bookingId);
    if (!booking) {
      return HttpResponse.json({ detail: "Booking not found." }, { status: 404 });
    }
    return HttpResponse.json(booking);
  }),

  http.post("/bookings/{bookingId}/confirm", ({ params }) => {
    const result = confirmBooking(params.bookingId);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: 409 });
    }
    return HttpResponse.json(result.booking);
  }),

  http.post("/bookings/{bookingId}/cancel", ({ params }) => {
    const result = cancelBooking(params.bookingId);
    if (!result.ok) {
      return HttpResponse.json({ detail: result.error }, { status: 409 });
    }
    return HttpResponse.json(result.booking);
  }),
];
