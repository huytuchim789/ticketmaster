"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Countdown } from "@/components/ui/countdown";
import { useCancelBooking } from "@/hooks/useCancelBooking";
import { useConfirmBooking } from "@/hooks/useConfirmBooking";
import type { Booking } from "@/types";

const statusVariant = {
  pending: "yellow",
  confirmed: "green",
  cancelled: "gray",
} as const;

export function BookingTimer({ booking }: { booking: Booking }) {
  const router = useRouter();
  const cancel = useCancelBooking(booking.id);
  const confirm = useConfirmBooking(booking.id);

  useEffect(() => {
    if (booking.status === "confirmed") {
      const timeout = setTimeout(() => router.push(`/events/${booking.eventId}`), 4000);
      return () => clearTimeout(timeout);
    }
  }, [booking.status, booking.eventId, router]);

  const handleConfirm = async () => {
    try {
      await confirm.mutateAsync();
      toast.success("Booking confirmed!");
    } catch {
      toast.error("Could not confirm booking.");
    }
  };

  const handleCancel = async () => {
    try {
      await cancel.mutateAsync();
      toast.info("Booking cancelled. Seats released.");
      router.push(`/events/${booking.eventId}`);
    } catch {
      toast.error("Could not cancel booking.");
    }
  };

  return (
    <div className="space-y-4 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <div className="flex items-center justify-between">
        <Badge variant={statusVariant[booking.status]}>{booking.status}</Badge>
        {booking.status === "pending" && booking.holdExpiresAt && (
          <div className="flex items-center gap-2 text-sm">
            <span className="text-slate-500">Hold expires in</span>
            <Countdown expiresAt={booking.holdExpiresAt} />
          </div>
        )}
      </div>

      {booking.status === "pending" && (
        <div className="flex gap-3">
          <Button className="flex-1" onClick={handleConfirm} loading={confirm.isPending}>
            Confirm booking
          </Button>
          <Button variant="secondary" onClick={handleCancel} loading={cancel.isPending}>
            Cancel
          </Button>
        </div>
      )}

      {booking.status === "confirmed" && (
        <p className="text-center text-sm text-emerald-700">
          Booking confirmed! Redirecting you back...
        </p>
      )}

      {booking.status === "cancelled" && (
        <p className="text-center text-sm text-slate-500">
          This booking has been cancelled.
        </p>
      )}
    </div>
  );
}
