"use client";

import { useMemo } from "react";

import { Spinner } from "@/components/ui/spinner";
import { useSeatMap } from "@/hooks/useSeatMap";
import { formatVND } from "@/lib/utils";

import { Seat } from "./seat";

function groupBySection<T extends { section: string }>(seats: T[]) {
  const map = new Map<string, T[]>();
  for (const seat of seats) {
    const list = map.get(seat.section) ?? [];
    list.push(seat);
    map.set(seat.section, list);
  }
  return [...map.entries()];
}

export function SeatMap({ eventId }: { eventId: string }) {
  const { data, isLoading, isError } = useSeatMap(eventId);

  const sections = useMemo(
    () => (data ? groupBySection(data.seats) : []),
    [data],
  );

  if (isLoading) return <Spinner />;
  if (isError || !data) {
    return <p className="text-sm text-red-600">Failed to load seat map.</p>;
  }

  return (
    <div className="space-y-6">
      <div className="mx-auto h-8 w-2/3 rounded-t-full bg-slate-800/80 text-center text-xs leading-8 text-white">
        STAGE
      </div>

      {sections.map(([section, seats]) => (
        <div key={section} className="space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-700">
              Section {section}
            </h4>
            <span className="text-xs text-slate-500">
              {formatVND(seats[0]?.price ?? 0)}
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {seats.map((seat) => (
              <Seat key={seat.id} seat={seat} seatStatus={seat.status} />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
