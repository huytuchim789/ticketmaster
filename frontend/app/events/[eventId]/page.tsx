"use client";

import { format } from "date-fns";
import Link from "next/link";
import { ArrowLeft, CalendarDays, MapPin } from "lucide-react";
import { useEvent } from "@/hooks/useEvent";
import { useSeatMap } from "@/hooks/useSeatMap";
import { useSeatSelection } from "@/stores/seat-selection";
import { formatVND } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { SeatMap } from "@/components/booking/seat-map";
import { CheckoutForm } from "@/components/booking/checkout-form";

const statusVariant = {
  active: "green",
  sold_out: "red",
  cancelled: "gray",
} as const;

export default function EventPage({ params }: { params: { eventId: string } }) {
  const { data: event, isLoading, isError } = useEvent(params.eventId);
  const { data: seatMap } = useSeatMap(params.eventId);
  const selectedSeats = Object.values(useSeatSelection((s) => s.selectedSeats));
  const selectedCount = selectedSeats.length;

  if (isLoading) return <Spinner />;
  if (isError || !event) {
    return <p className="text-sm text-red-600">Event not found.</p>;
  }

  const totalPrice = selectedSeats.reduce((sum, s) => sum + s.price, 0);

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center px-4 py-4">
          <Link
            href="/"
            className="flex items-center gap-1 text-sm text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to events
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="mb-8">
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-bold text-slate-900">{event.name}</h1>
            <Badge variant={statusVariant[event.status]}>{event.status}</Badge>
          </div>
          <p className="mt-2 max-w-3xl text-slate-600">{event.description}</p>

          <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-600">
            <span className="flex items-center gap-2">
              <CalendarDays className="h-4 w-4 text-slate-400" />
              {format(new Date(event.startDate), "EEE, MMM d, yyyy • HH:mm")}
            </span>
            <span className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-slate-400" />
              {event.venue.name}, {event.venue.city}
            </span>
            {event.performers.length > 0 && (
              <span className="text-slate-500">
                Starring: {event.performers.map((p) => p.name).join(", ")}
              </span>
            )}
          </div>
        </div>

        <div className="grid gap-8 lg:grid-cols-[1fr_340px]">
          <div>
            <h2 className="mb-4 text-lg font-semibold text-slate-900">
              Select your seats
            </h2>
            <SeatMap eventId={event.id} />
          </div>

          <aside className="h-fit rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 lg:sticky lg:top-6">
            {seatMap && (
              <div className="mb-4 text-xs text-slate-500">
                Available {seatMap.seats.filter((s) => s.status === "available").length} ·{" "}
                Reserved {seatMap.seats.filter((s) => s.status === "reserved").length}
              </div>
            )}

            {selectedCount === 0 ? (
              <p className="py-8 text-center text-sm text-slate-500">
                Select seats on the map to continue.
              </p>
            ) : (
              <>
                <h3 className="mb-3 text-sm font-semibold text-slate-900">
                  Your selection ({selectedCount})
                </h3>
                <ul className="mb-4 max-h-40 space-y-1 overflow-y-auto text-sm text-slate-600">
                  {selectedSeats.map((seat) => (
                    <li key={seat.id}>
                      Section {seat.section} · Row {seat.row} · Seat {seat.seatNumber}
                    </li>
                  ))}
                </ul>
                <div className="mb-4 flex items-center justify-between border-t border-slate-200 pt-4">
                  <span className="text-sm text-slate-600">Total</span>
                  <span className="text-lg font-bold text-slate-900">
                    {formatVND(totalPrice)}
                  </span>
                </div>
                <CheckoutForm eventId={event.id} seats={selectedSeats} />
              </>
            )}
          </aside>
        </div>
      </main>
    </div>
  );
}
