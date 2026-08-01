import { HttpResponse } from "msw";
import { createOpenApiHttp } from "openapi-msw";
import type { paths } from "@/types";
import { cancelBooking, confirmBooking, getBooking } from "../db";

const http = createOpenApiHttp<paths>({ baseUrl: "*/api/v1" });

export const bookingsHandlers = [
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
