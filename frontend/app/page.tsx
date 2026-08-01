"use client";

import Link from "next/link";
import { useMemo, useRef } from "react";

import { EventCard } from "@/components/events/event-card";
import { SearchBar } from "@/components/events/search-bar";
import { SiteHeader } from "@/components/layout/site-header";
import { Spinner } from "@/components/ui/spinner";
import { useEvents } from "@/hooks/useEvents";
import { useInfiniteScroll } from "@/hooks/useInfiniteScroll";
import { useSearchStore } from "@/stores/search-store";

export default function Home() {
  const { search, genre } = useSearchStore();
  const filters = useMemo(() => ({ search, genre }), [search, genre]);
  const {
    data,
    isLoading,
    isError,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useEvents(filters);

  const sentinelRef = useRef<HTMLDivElement | null>(null);
  useInfiniteScroll(sentinelRef, !!hasNextPage && !isError, fetchNextPage);

  const events = useMemo(() => {
    return data?.pages.flatMap((page) => page.items) ?? [];
  }, [data]);

  return (
    <div className="min-h-screen">
      <SiteHeader />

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

        {!isLoading && !isError && (
          <>
            {events.length === 0 ? (
              <p className="py-16 text-center text-slate-500">
                No events match your search.
              </p>
            ) : (
              <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {events.map((event) => (
                  <Link key={event.id} href={`/events/${event.id}`}>
                    <EventCard event={event} />
                  </Link>
                ))}
              </div>
            )}
            {isFetchingNextPage && (
              <div className="py-8">
                <Spinner />
              </div>
            )}
            <div ref={sentinelRef} />
            {!isFetchingNextPage && !hasNextPage && events.length > 0 && (
              <p className="mt-8 text-center text-sm text-slate-500">
                You’ve seen all events.
              </p>
            )}
          </>
        )}
      </main>
    </div>
  );
}
