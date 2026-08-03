import { useMutation } from "@tanstack/react-query";
import { payBooking } from "@/lib/api";

export function usePayBooking() {
  return useMutation({
    mutationFn: (bookingId: string) => payBooking(bookingId),
  });
}
