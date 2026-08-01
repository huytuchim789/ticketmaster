import { useQuery } from "@tanstack/react-query";
import { listEvents } from "@/lib/api";

export interface EventFilters {
  search?: string;
  genre?: string;
  from?: string;
  to?: string;
}

export const eventsKey = (filters: EventFilters) =>
  ["events", filters] as const;

export function useEvents(filters: EventFilters = {}) {
  return useQuery({
    queryKey: eventsKey(filters),
    queryFn: () => listEvents(filters),
    placeholderData: (previous) => previous,
  });
}
