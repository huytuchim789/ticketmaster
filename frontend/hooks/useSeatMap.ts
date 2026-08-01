import { useQuery } from "@tanstack/react-query";
import { getSeatMap } from "@/lib/api";

export const seatMapKey = (eventId: string) => ["seatMap", eventId] as const;

export function useSeatMap(eventId: string) {
  return useQuery({
    queryKey: seatMapKey(eventId),
    queryFn: () => getSeatMap(eventId),
    enabled: Boolean(eventId),
    refetchInterval: 30 * 1000,
  });
}
