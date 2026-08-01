import { useQuery } from "@tanstack/react-query";
import { getBooking } from "@/lib/api";

export const bookingKey = (bookingId: string) =>
  ["booking", bookingId] as const;

export function useBooking(bookingId: string) {
  return useQuery({
    queryKey: bookingKey(bookingId),
    queryFn: () => getBooking(bookingId),
    enabled: Boolean(bookingId),
    refetchInterval: 10 * 1000,
  });
}
