import { useQuery } from "@tanstack/react-query";
import { getEvent } from "@/lib/api";

export const eventKey = (eventId: string) => ["event", eventId] as const;

export function useEvent(eventId: string) {
  return useQuery({
    queryKey: eventKey(eventId),
    queryFn: () => getEvent(eventId),
    enabled: Boolean(eventId),
  });
}
