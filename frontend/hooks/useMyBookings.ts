import { useQuery } from "@tanstack/react-query";
import { listBookings } from "@/lib/api";

export const myBookingsKey = () => ["my-bookings"] as const;

export function useMyBookings() {
  return useQuery({
    queryKey: myBookingsKey(),
    queryFn: () => listBookings(),
    staleTime: 30_000,
  });
}
