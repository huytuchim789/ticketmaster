import { useMutation, useQueryClient } from "@tanstack/react-query";

import { myBookingsKey } from "@/hooks/useMyBookings";
import { cancelBooking } from "@/lib/api";

export function useCancelBooking() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (bookingId: string) => cancelBooking(bookingId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: myBookingsKey() });
    },
  });
}
