import type { BookingStatus, PaymentStatus, TicketStatus } from "@/types";

export const HTTP_STATUS = {
  OK: 200,
  CREATED: 201,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  NOT_FOUND: 404,
  CONFLICT: 409,
} as const;

export const BOOKING_STATUS: Record<BookingStatus, BookingStatus> = {
  reserved: "reserved",
  confirmed: "confirmed",
  cancelled: "cancelled",
  expired: "expired",
};

export const TICKET_STATUS: Record<TicketStatus, TicketStatus> = {
  available: "available",
  reserved: "reserved",
  sold: "sold",
};

export const PAYMENT_STATUS: Record<PaymentStatus, PaymentStatus> = {
  unpaid: "unpaid",
  paid: "paid",
};
