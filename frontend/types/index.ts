import type { components, operations, paths } from "./api-types";

export type AuthResponse = components["schemas"]["AuthResponse"];
export type Error = components["schemas"]["Error"];
export type Event = components["schemas"]["Event"];
export type EventListResponse = components["schemas"]["EventListResponse"];
export type LoginRequest = components["schemas"]["LoginRequest"];
export type Performer = components["schemas"]["Performer"];
export type RegisterRequest = components["schemas"]["RegisterRequest"];
export type User = components["schemas"]["User"];
export type Venue = components["schemas"]["Venue"];

export type { components, operations, paths };
