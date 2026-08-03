import { useQuery } from "@tanstack/react-query";
import { listEventTickets } from "@/lib/api";

export const eventTicketsKey = (eventId: string) =>
  ["event", eventId, "tickets"] as const;

export function useEventTickets(eventId: string) {
  return useQuery({
    queryKey: eventTicketsKey(eventId),
    queryFn: () => listEventTickets(eventId),
    enabled: Boolean(eventId),
    staleTime: 30_000,
  });
}
