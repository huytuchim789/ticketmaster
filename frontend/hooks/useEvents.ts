import { useInfiniteQuery } from "@tanstack/react-query";
import { listEvents } from "@/lib/api";

export interface EventFilters {
  search?: string;
  genre?: string;
  from?: string;
  to?: string;
}

export const eventsKey = (filters: EventFilters) =>
  ["events", filters] as const;

const EVENTS_LIMIT = 12;

export function useEvents(filters: EventFilters = {}) {
  return useInfiniteQuery({
    queryKey: eventsKey(filters),
    queryFn: async ({ pageParam = 1 }) =>
      listEvents({ ...filters, page: pageParam, limit: EVENTS_LIMIT }),
    getNextPageParam: (lastPage) =>
      lastPage.hasMore ? (lastPage.page ?? 1) + 1 : undefined,
    initialPageParam: 1,
    placeholderData: (previous) => previous,
    staleTime: 60_000,
  });
}

