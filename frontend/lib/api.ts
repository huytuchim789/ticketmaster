import axios from "axios";

import type {
  Booking,
  Event,
  EventListResponse,
  ReservationRequest,
  SeatMap,
} from "@/types";

export const apiClient = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

export async function listEvents(params?: {
  search?: string;
  genre?: string;
  from?: string;
  to?: string;
}): Promise<EventListResponse> {
  const { data } = await apiClient.get<EventListResponse>("/events", {
    params,
  });
  return data;
}

export async function getEvent(eventId: string): Promise<Event> {
  const { data } = await apiClient.get<Event>(`/events/${eventId}`);
  return data;
}

export async function getSeatMap(eventId: string): Promise<SeatMap> {
  const { data } = await apiClient.get<SeatMap>(`/events/${eventId}/seats`);
  return data;
}

export async function reserveTickets(
  eventId: string,
  payload: ReservationRequest,
): Promise<Booking> {
  const { data } = await apiClient.post<Booking>(
    `/events/${eventId}/reservations`,
    payload,
  );
  return data;
}

export async function getBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.get<Booking>(`/bookings/${bookingId}`);
  return data;
}

export async function confirmBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.post<Booking>(
    `/bookings/${bookingId}/confirm`,
  );
  return data;
}

export async function cancelBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.post<Booking>(
    `/bookings/${bookingId}/cancel`,
  );
  return data;
}
