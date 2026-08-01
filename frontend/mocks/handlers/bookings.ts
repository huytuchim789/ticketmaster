import { HttpResponse } from "msw";
import { cancelBooking, confirmBooking, getBooking } from "../db";
import { http } from "./http";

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
