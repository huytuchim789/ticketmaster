import { useMutation } from "@tanstack/react-query";
import { checkoutBooking } from "@/lib/api";

export function useCheckoutBooking() {
  return useMutation({
    mutationFn: (bookingId: string) => checkoutBooking(bookingId),
  });
}
