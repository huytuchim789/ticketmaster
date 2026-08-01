import { format } from "date-fns";
import { CalendarDays,MapPin } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { Event } from "@/types";

export function EventCard({ event }: { event: Event }) {
  const statusVariant = {
    active: "green",
    sold_out: "red",
    cancelled: "gray",
  } as const;

  return (
    <div className="group flex flex-col rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition hover:shadow-md hover:ring-indigo-200">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold text-slate-900 group-hover:text-indigo-700">
            {event.name}
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            {event.performers.map((p) => p.name).join(", ") || "Various artists"}
          </p>
        </div>
        <Badge variant={statusVariant[event.status]}>{event.status}</Badge>
      </div>

      <div className="mt-auto space-y-2 text-sm text-slate-600">
        <div className="flex items-center gap-2">
          <CalendarDays className="h-4 w-4 text-slate-400" />
          <span>{format(new Date(event.startDate), "EEE, MMM d, yyyy")}</span>
          <span className="text-slate-400">
            {format(new Date(event.startDate), "HH:mm")}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-slate-400" />
          <span>
            {event.venue.name} · {event.venue.city}
          </span>
        </div>
      </div>
    </div>
  );
}
