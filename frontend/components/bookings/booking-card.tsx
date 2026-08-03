"use client";

import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useCancelBooking } from "@/hooks/useCancelBooking";
import { BOOKING_STATUS } from "@/lib/constants";
import { formatVND } from "@/lib/utils";
import type { Booking } from "@/types";

const statusVariant: Record<
  Booking["status"],
  "green" | "yellow" | "red" | "gray"
> = {
  reserved: "yellow",
  confirmed: "green",
  cancelled: "gray",
  expired: "red",
};

export function BookingCard({ booking }: { booking: Booking }) {
  const cancelMutation = useCancelBooking();

  function handleCancel(event: React.MouseEvent) {
    event.preventDefault();
    event.stopPropagation();
    cancelMutation.mutate(booking.id);
  }

  return (
    <div className="flex h-full flex-col rounded-xl border border-slate-200 bg-white p-5 transition-shadow hover:shadow-sm">
      <Link href={`/events/${booking.eventId}`} className="flex flex-col gap-3">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="font-semibold text-slate-900">
              Booking #{booking.id.slice(0, 8)}
            </p>
            <p className="mt-0.5 text-sm text-slate-500">
              {formatVND(booking.totalPrice)} · {booking.quantity} seat
              {booking.quantity > 1 ? "s" : ""}
            </p>
          </div>
          <Badge variant={statusVariant[booking.status]}>{booking.status}</Badge>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {booking.seats.map((seat) => (
            <span
              key={seat.id}
              className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600"
            >
              {seat.section} {seat.row}
              {seat.seatNumber}
            </span>
          ))}
        </div>

        <p className="text-xs text-slate-400">
          {booking.status === BOOKING_STATUS.reserved && booking.expiresAt
            ? `Held until ${new Date(booking.expiresAt).toLocaleString()}`
            : booking.status === BOOKING_STATUS.confirmed
              ? `Paid ${booking.paidAt ? new Date(booking.paidAt).toLocaleString() : ""}`
              : `Created ${new Date(booking.createdAt).toLocaleString()}`}
        </p>
      </Link>

      {booking.status === BOOKING_STATUS.reserved && (
        <div className="mt-3 flex justify-end border-t border-slate-100 pt-3">
          <Button
            variant="danger"
            size="sm"
            disabled={cancelMutation.isPending}
            onClick={handleCancel}
          >
            {cancelMutation.isPending ? "Cancelling…" : "Cancel"}
          </Button>
        </div>
      )}
    </div>
  );
}
