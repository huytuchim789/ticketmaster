"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { usePayBooking } from "@/hooks/usePayBooking";
import { getErrorMessage, getErrorStatus } from "@/lib/api";
import { HTTP_STATUS } from "@/lib/constants";
import { formatVND } from "@/lib/utils";
import type { Booking } from "@/types";

interface PaymentStepProps {
  booking: Booking;
  clientSecret: string;
  onPaid: (booking: Booking) => void;
}

export function PaymentStep({ booking, clientSecret, onPaid }: PaymentStepProps) {
  const pay = usePayBooking();
  const [error, setError] = useState<string | null>(null);

  const paymentIntentId = clientSecret.split("_secret_")[0];

  const handlePay = async () => {
    setError(null);
    try {
      const paid = await pay.mutateAsync(booking.id);
      onPaid(paid);
    } catch (err) {
      if (getErrorStatus(err) === HTTP_STATUS.CONFLICT) {
        setError(
          "Payment could not be completed yet — the payment intent is not confirmed. " +
            "Your seats are still reserved; try again in a moment.",
        );
      } else {
        setError(getErrorMessage(err));
      }
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 p-6">
      <h3 className="text-lg font-semibold text-slate-900">Payment</h3>
      <p className="mt-1 text-sm text-slate-600">
        Demo checkout — no real charge will be made.
      </p>

      <dl className="mt-4 space-y-2 text-sm">
        <div className="flex justify-between text-slate-600">
          <dt>Seats</dt>
          <dd className="text-slate-900">
            {booking.seats
              .map((s) => `${s.section} ${s.row}${s.seatNumber}`)
              .join(", ")}
          </dd>
        </div>
        <div className="flex justify-between text-slate-600">
          <dt>Payment intent</dt>
          <dd className="font-mono text-xs text-slate-500">{paymentIntentId}</dd>
        </div>
        <div className="flex justify-between border-t border-slate-100 pt-2 text-slate-600">
          <dt>Total</dt>
          <dd className="font-semibold text-slate-900">
            {formatVND(booking.totalPrice)}
          </dd>
        </div>
      </dl>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      <Button
        className="mt-5 w-full"
        size="lg"
        loading={pay.isPending}
        onClick={handlePay}
      >
        Pay {formatVND(booking.totalPrice)}
      </Button>
    </div>
  );
}
