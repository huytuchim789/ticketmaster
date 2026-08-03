"use client";

import { CalendarCheck2 } from "lucide-react";
import Link from "next/link";

import { BookingCard } from "@/components/bookings/booking-card";
import { SiteHeader } from "@/components/layout/site-header";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { useMyBookings } from "@/hooks/useMyBookings";
import { useAuthStore } from "@/stores/auth-store";

export default function MyBookingsPage() {
  const user = useAuthStore((s) => s.user);
  const { data, isLoading, isError } = useMyBookings();

  if (!user) {
    return (
      <div className="min-h-screen">
        <SiteHeader />
        <main className="mx-auto max-w-4xl px-4 py-16 text-center">
          <p className="text-slate-600">Please log in to view your bookings.</p>
          <Link
            href="/login"
            className="mt-4 inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-700"
          >
            Log in
          </Link>
        </main>
      </div>
    );
  }

  const bookings = data?.items ?? [];

  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main className="mx-auto max-w-4xl px-4 py-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">My bookings</h1>
            <p className="mt-1 text-sm text-slate-600">
              {user.name}, here are your tickets.
            </p>
          </div>
          <Link href="/">
            <Button variant="secondary" size="sm">
              Browse events
            </Button>
          </Link>
        </div>

        {isLoading && <Spinner />}
        {isError && (
          <p className="text-sm text-red-600">Failed to load bookings.</p>
        )}

        {!isLoading && !isError && bookings.length === 0 && (
          <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-slate-300 py-16 text-slate-400">
            <CalendarCheck2 className="h-8 w-8" />
            <p>You don&apos;t have any bookings yet.</p>
          </div>
        )}

        {!isLoading && !isError && bookings.length > 0 && (
          <div className="grid gap-4 sm:grid-cols-2">
            {bookings.map((booking) => (
              <BookingCard key={booking.id} booking={booking} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
