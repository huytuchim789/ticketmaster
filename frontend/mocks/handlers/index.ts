import { authHandlers } from "./auth";
import { bookingsHandlers } from "./bookings";
import { eventsHandlers } from "./events";

export const handlers = [
  ...authHandlers,
  ...eventsHandlers,
  ...bookingsHandlers,
];
