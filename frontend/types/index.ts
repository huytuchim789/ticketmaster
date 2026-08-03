import type { components, operations, paths } from "./api-types";

export type AuthResponse = components["schemas"]["AuthResponse"];
export type Booking = components["schemas"]["Booking"];
export type BookingCreateRequest = components["schemas"]["BookingCreateRequest"];
export type BookingListResponse = components["schemas"]["BookingListResponse"];
export type BookingSeat = components["schemas"]["BookingSeat"];
export type BookingStatus = components["schemas"]["BookingStatus"];
export type CheckoutResponse = components["schemas"]["CheckoutResponse"];
export type Error = components["schemas"]["Error"];
export type Event = components["schemas"]["Event"];
export type EventListResponse = components["schemas"]["EventListResponse"];
export type LoginRequest = components["schemas"]["LoginRequest"];
export type PaymentStatus = components["schemas"]["PaymentStatus"];
export type Performer = components["schemas"]["Performer"];
export type RegisterRequest = components["schemas"]["RegisterRequest"];
export type SeatEvent = components["schemas"]["SeatEvent"];
export type SeatSnapshot = components["schemas"]["SeatSnapshot"];
export type Ticket = components["schemas"]["Ticket"];
export type TicketListResponse = components["schemas"]["TicketListResponse"];
export type TicketStatus = components["schemas"]["TicketStatus"];
export type User = components["schemas"]["User"];
export type Venue = components["schemas"]["Venue"];

export type { components, operations, paths };
