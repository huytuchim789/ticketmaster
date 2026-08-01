import { useMutation, useQueryClient } from "@tanstack/react-query";
import { reserveTickets } from "@/lib/api";
import type { ReservationRequest } from "@/types";
import { seatMapKey } from "./useSeatMap";

export function useReserveTickets(eventId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: ReservationRequest) =>
      reserveTickets(eventId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: seatMapKey(eventId) });
    },
  });
}
