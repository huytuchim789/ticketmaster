import axios from "axios";

import type {
  AuthResponse,
  Event,
  EventListResponse,
  LoginRequest,
  RegisterRequest,
  User,
} from "@/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1";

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
