import { useMutation, useQueryClient } from "@tanstack/react-query";
import { confirmBooking } from "@/lib/api";
import { bookingKey } from "./useBooking";

export function useConfirmBooking(bookingId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => confirmBooking(bookingId),
    onSuccess: async (booking) => {
      await queryClient.setQueryData(bookingKey(bookingId), booking);
    },
  });
}
