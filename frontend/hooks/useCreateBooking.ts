import { useMutation } from "@tanstack/react-query";
import { createBooking } from "@/lib/api";
import type { BookingCreateRequest } from "@/types";

export function useCreateBooking() {
  return useMutation({
    mutationFn: (payload: BookingCreateRequest) => createBooking(payload),
  });
}
