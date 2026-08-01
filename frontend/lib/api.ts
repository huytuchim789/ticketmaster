import axios from "axios";

import type {
  AuthResponse,
  Booking,
  Event,
  EventListResponse,
  LoginRequest,
  RegisterRequest,
  ReservationRequest,
  SeatMap,
  User,
} from "@/types";

export const apiClient = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

export function setAuthToken(token: string | null) {
  if (token) {
    apiClient.defaults.headers.common["Authorization"] = `Bearer ${token}`;
  } else {
    delete apiClient.defaults.headers.common["Authorization"];
  }
}

export async function register(payload: RegisterRequest): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/register", payload);
  return data;
}

export async function login(payload: LoginRequest): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload);
  return data;
}

export async function getMe(): Promise<User> {
  const { data } = await apiClient.get<User>("/auth/me");
  return data;
}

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
