"use client";

import { Ticket } from "lucide-react";
import Link from "next/link";
import { useMemo } from "react";

import { EventCard } from "@/components/events/event-card";
import { SearchBar } from "@/components/events/search-bar";
import { Spinner } from "@/components/ui/spinner";
import { useEvents } from "@/hooks/useEvents";
import { useSearchStore } from "@/stores/search-store";

export default function Home() {
  const { search, genre } = useSearchStore();
  const filters = useMemo(() => ({ search, genre }), [search, genre]);
  const { data, isLoading, isError } = useEvents(filters);

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center gap-2 px-4 py-5">
          <Ticket className="h-7 w-7 text-indigo-600" />
          <span className="text-xl font-bold text-slate-900">Ticketmaster</span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Find your next event</h1>
          <p className="mt-1 text-slate-600">
            Live concerts, sports and shows near you.
          </p>
        </div>

        <div className="mb-8">
          <SearchBar />
        </div>

        {isLoading && <Spinner />}
        {isError && (
          <p className="text-sm text-red-600">Failed to load events.</p>
        )}

        {data && (
          <>
            {data.items.length === 0 ? (
              <p className="py-16 text-center text-slate-500">
                No events match your search.
              </p>
            ) : (
              <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {data.items.map((event) => (
                  <Link key={event.id} href={`/events/${event.id}`}>
                    <EventCard event={event} />
                  </Link>
                ))}
              </div>
            )}
            <p className="mt-8 text-sm text-slate-500">
              Showing {data.items.length} of {data.total} events
            </p>
          </>
        )}
      </main>
    </div>
  );
}
