import { useMutation, useQueryClient } from "@tanstack/react-query";
import { cancelBooking } from "@/lib/api";
import { bookingKey } from "./useBooking";

export function useCancelBooking(bookingId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => cancelBooking(bookingId),
    onSuccess: async (booking) => {
      await queryClient.setQueryData(bookingKey(bookingId), booking);
    },
  });
}
