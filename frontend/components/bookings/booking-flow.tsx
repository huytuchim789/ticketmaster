"use client";

import { useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";

import { PaymentStep } from "@/components/bookings/payment-step";
import { SeatMap } from "@/components/bookings/seat-map";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { useCheckoutBooking } from "@/hooks/useCheckoutBooking";
import { useCreateBooking } from "@/hooks/useCreateBooking";
import { eventTicketsKey,useEventTickets } from "@/hooks/useEventTickets";
import { myBookingsKey } from "@/hooks/useMyBookings";
import { useSeatStream } from "@/hooks/useSeatStream";
import { getErrorMessage, getErrorStatus } from "@/lib/api";
import { HTTP_STATUS, TICKET_STATUS } from "@/lib/constants";
import {
  MAX_SEATS_PER_BOOKING,
  selectedTotal,
  toggleSeat,
} from "@/lib/seat-selection";
import { formatVND } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth-store";
import type { Booking, Event, Ticket } from "@/types";

type Step = "select" | "pay" | "done";

export function BookingFlow({ event }: { event: Event }) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);

  const { data, isLoading, isError } = useEventTickets(event.id);
  const [step, setStep] = useState<Step>("select");
  const { live } = useSeatStream(step === "select" ? event.id : null);
  const createBooking = useCreateBooking();
  const checkout = useCheckoutBooking();

  const [selected, setSelected] = useState<string[]>([]);
  const [idempotencyKey, setIdempotencyKey] = useState(() => crypto.randomUUID());
  const [booking, setBooking] = useState<Booking | null>(null);
  const [clientSecret, setClientSecret] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [paid, setPaid] = useState<Booking | null>(null);

  const tickets = useMemo(() => data?.items ?? [], [data]);
  const total = selectedTotal(tickets, selected);
  const selectionSignature = [...selected].sort().join(",");
  const prevTicketsRef = useRef<Ticket[]>(tickets);
  const ownSeatsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    setIdempotencyKey(crypto.randomUUID());
  }, [selectionSignature]);

  useEffect(() => {
    if (step !== "select") return;
    const prev = prevTicketsRef.current;
    if (prev === tickets) return;
    prevTicketsRef.current = tickets;

    const newlyTaken = selected.filter((id) => {
      if (ownSeatsRef.current.has(id)) return false;
      const before = prev.find((t) => t.id === id);
      const now = tickets.find((t) => t.id === id);
      return (
        before?.status === TICKET_STATUS.available &&
        now !== undefined &&
        now.status !== TICKET_STATUS.available
      );
    });

    if (newlyTaken.length > 0) {
      const labels = newlyTaken
        .map((id) => {
          const t = tickets.find((x) => x.id === id);
          return t ? `${t.section} ${t.row}${t.seatNumber}` : id;
        })
        .join(", ");
      toast.info(
        `${labels} ${newlyTaken.length > 1 ? "were" : "was"} just taken by another user.`,
      );
      setSelected((current) => current.filter((id) => !newlyTaken.includes(id)));
    }
  }, [step, tickets, selected]);

  const handleToggle = useCallback((seatId: string) => {
    setSelected((prev) => toggleSeat(prev, seatId));
  }, []);

  const refreshTickets = () =>
    queryClient.invalidateQueries({ queryKey: eventTicketsKey(event.id) });

  const handleContinue = async () => {
    if (selected.length === 0) return;
    if (!user) {
      router.push("/login");
      return;
    }
    setError(null);
    ownSeatsRef.current = new Set(selected);
    try {
      const created = await createBooking.mutateAsync({
        eventId: event.id,
        seatIds: selected,
        idempotencyKey,
      });
      const checkoutResult = await checkout.mutateAsync(created.id);
      setBooking(created);
      setClientSecret(checkoutResult.clientSecret);
      setSelected([]);
      setStep("pay");
    } catch (err) {
      ownSeatsRef.current = new Set();
      if (getErrorStatus(err) === HTTP_STATUS.UNAUTHORIZED) {
        router.push("/login");
        return;
      }
      if (getErrorStatus(err) === HTTP_STATUS.CONFLICT) {
        void refreshTickets();
      }
      setError(getErrorMessage(err));
    }
  };

  const handlePaid = (paidBooking: Booking) => {
    setPaid(paidBooking);
    setSelected([]);
    setStep("done");
    void refreshTickets();
    void queryClient.invalidateQueries({ queryKey: myBookingsKey() });
  };

  if (isLoading) return <Spinner />;
  if (isError) {
    return <p className="text-sm text-red-600">Failed to load seats.</p>;
  }

  return (
    <section className="mt-10">
      <div className="mb-4">
        <h2 className="text-2xl font-bold text-slate-900">Choose your seats</h2>
        <p className="mt-1 text-sm text-slate-600">
          Select up to {MAX_SEATS_PER_BOOKING} seats. Seats are held while you
          complete checkout, and can be taken by another user at any time.
        </p>
      </div>

      {step === "select" && (
        <>
          <SeatMap
            tickets={tickets}
            selected={selected}
            onToggle={handleToggle}
            live={live}
          />

          <div className="sticky bottom-4 mt-8 rounded-xl border border-slate-200 bg-white/95 p-4 shadow-sm backdrop-blur">
            <div className="flex items-center justify-between gap-4">
              <div className="text-sm">
                <p className="font-semibold text-slate-900">
                  {selected.length > 0
                    ? `${selected.length} seat${selected.length > 1 ? "s" : ""} · ${formatVND(total)}`
                    : "No seats selected"}
                </p>
                {!user && (
                  <p className="text-xs text-slate-500">
                    You&apos;ll need to log in to complete your booking.
                  </p>
                )}
              </div>
              <Button
                size="lg"
                disabled={selected.length === 0}
                loading={createBooking.isPending || checkout.isPending}
                onClick={handleContinue}
              >
                Continue to checkout
              </Button>
            </div>
            {error && (
              <p className="mt-3 text-sm text-red-600">{error}</p>
            )}
          </div>
        </>
      )}

      {step === "pay" && booking && clientSecret && (
        <PaymentStep booking={booking} clientSecret={clientSecret} onPaid={handlePaid} />
      )}

      {step === "done" && paid && <SuccessPanel booking={paid} eventId={event.id} />}
    </section>
  );
}

function SuccessPanel({ booking, eventId }: { booking: Booking; eventId: string }) {
  return (
    <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-6">
      <h3 className="text-lg font-semibold text-emerald-900">
        Booking confirmed!
      </h3>
      <p className="mt-1 text-sm text-emerald-800">
        {booking.quantity} seat{booking.quantity > 1 ? "s" : ""} ·{" "}
        {formatVND(booking.totalPrice)} ·{" "}
        {booking.seats.map((s) => `${s.section} ${s.row}${s.seatNumber}`).join(", ")}
      </p>
      <div className="mt-4 flex gap-3">
        <Link
          href={`/events/${eventId}`}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-white px-4 py-2 text-sm font-medium text-slate-700 ring-1 ring-inset ring-slate-300 transition-colors hover:bg-slate-50"
        >
          Back to event
        </Link>
        <Link
          href="/bookings"
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-700"
        >
          View my bookings
        </Link>
      </div>
    </div>
  );
}
