import axios from "axios";

import type {
  AuthResponse,
  Booking,
  BookingCreateRequest,
  BookingListResponse,
  CheckoutResponse,
  Event,
  EventListResponse,
  LoginRequest,
  RegisterRequest,
  TicketListResponse,
  User,
} from "@/types";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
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
  page?: number;
  limit?: number;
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

export async function listEventTickets(
  eventId: string,
  params?: { section?: string },
): Promise<TicketListResponse> {
  const { data } = await apiClient.get<TicketListResponse>(
    `/events/${eventId}/tickets`,
    { params },
  );
  return data;
}

export async function createBooking(
  payload: BookingCreateRequest,
): Promise<Booking> {
  const { data } = await apiClient.post<Booking>("/bookings", payload);
  return data;
}

export async function getBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.get<Booking>(`/bookings/${bookingId}`);
  return data;
}

export async function checkoutBooking(
  bookingId: string,
): Promise<CheckoutResponse> {
  const { data } = await apiClient.post<CheckoutResponse>(
    `/bookings/${bookingId}/checkout`,
  );
  return data;
}

export async function payBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.post<Booking>(`/bookings/${bookingId}/pay`);
  return data;
}

export async function listBookings(): Promise<BookingListResponse> {
  const { data } = await apiClient.get<BookingListResponse>("/bookings");
  return data;
}

export async function cancelBooking(bookingId: string): Promise<Booking> {
  const { data } = await apiClient.delete<Booking>(`/bookings/${bookingId}`);
  return data;
}

export function getErrorStatus(error: unknown): number | undefined {
  if (axios.isAxiosError(error)) return error.response?.status;
  return undefined;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)
      ?.detail;
    if (typeof detail === "string") return detail;
    return error.message;
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}
