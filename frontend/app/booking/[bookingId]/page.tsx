"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";

import { BookingTimer } from "@/components/booking/booking-timer";
import { Spinner } from "@/components/ui/spinner";
import { useBooking } from "@/hooks/useBooking";
import { formatVND } from "@/lib/utils";

export default function BookingPage({
  params,
}: {
  params: { bookingId: string };
}) {
  const { data: booking, isLoading, isError } = useBooking(params.bookingId);

  if (isLoading) return <Spinner />;
  if (isError || !booking) {
    return <p className="text-sm text-red-600">Booking not found.</p>;
  }

  const totalPrice = booking.seats.reduce((sum, s) => sum + s.price, 0);

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center px-4 py-4">
          <Link
            href={`/events/${booking.eventId}`}
            className="flex items-center gap-1 text-sm text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to event
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-8">
        <h1 className="mb-6 text-2xl font-bold text-slate-900">Your booking</h1>

        <BookingTimer booking={booking} />

        <div className="mt-6 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <dl className="space-y-4 text-sm">
            <div className="flex justify-between">
              <dt className="text-slate-500">Booking ID</dt>
              <dd className="font-mono text-slate-700">{booking.id}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Name</dt>
              <dd className="text-slate-700">{booking.customerName}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Email</dt>
              <dd className="text-slate-700">{booking.customerEmail}</dd>
            </div>
          </dl>

          <div className="mt-4 border-t border-slate-200 pt-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">
              Seats ({booking.seats.length})
            </h2>
            <ul className="space-y-1 text-sm text-slate-600">
              {booking.seats.map((seat) => (
                <li key={seat.id}>
                  Section {seat.section} · Row {seat.row} · Seat {seat.seatNumber}
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-4 flex items-center justify-between border-t border-slate-200 pt-4">
            <span className="text-sm text-slate-600">Total</span>
            <span className="text-lg font-bold text-slate-900">
              {formatVND(totalPrice)}
            </span>
          </div>
        </div>
      </main>
    </div>
  );
}
