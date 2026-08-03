"use client";

import { format } from "date-fns";
import { ArrowLeft, CalendarDays, MapPin } from "lucide-react";
import Link from "next/link";

import { BookingFlow } from "@/components/bookings/booking-flow";
import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import { useEvent } from "@/hooks/useEvent";

const statusVariant = {
  active: "green",
  sold_out: "red",
  cancelled: "gray",
} as const;

export default function EventPage({ params }: { params: { eventId: string } }) {
  const { data: event, isLoading, isError } = useEvent(params.eventId);

  if (isLoading) return <Spinner />;
  if (isError || !event) {
    return <p className="text-sm text-red-600">Event not found.</p>;
  }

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

        {event.status === "active" ? (
          <BookingFlow event={event} />
        ) : (
          <p className="mt-10 text-sm font-medium text-slate-400">
            {event.status === "sold_out"
              ? "This event is sold out."
              : "This event is no longer accepting bookings."}
          </p>
        )}
      </main>
    </div>
  );
}
