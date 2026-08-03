"use client";

import { Armchair } from "lucide-react";

import { TICKET_STATUS } from "@/lib/constants";
import { groupTickets, type SeatSectionGroup } from "@/lib/seat-selection";
import { formatVND } from "@/lib/utils";
import type { Ticket, TicketStatus } from "@/types";

interface SeatMapProps {
  tickets: Ticket[];
  selected: string[];
  onToggle: (seatId: string) => void;
}

const statusStyle: Record<TicketStatus, string> = {
  available: "bg-white text-slate-500 hover:bg-indigo-100 hover:text-indigo-700",
  reserved: "bg-slate-100 text-slate-300 cursor-not-allowed",
  sold: "bg-slate-200 text-slate-300 cursor-not-allowed",
};

export function SeatMap({ tickets, selected, onToggle }: SeatMapProps) {
  const sections = groupTickets(tickets);

  return (
    <div className="space-y-8">
      <div className="mx-auto w-full max-w-2xl rounded-full bg-slate-800 px-8 py-3 text-center text-xs font-semibold uppercase tracking-widest text-slate-200">
        Stage
      </div>

      <div className="space-y-6">
        {sections.map((section) => (
          <SeatSection
            key={section.section}
            section={section}
            selected={selected}
            onToggle={onToggle}
          />
        ))}
      </div>
    </div>
  );
}

function SeatSection({
  section,
  selected,
  onToggle,
}: {
  section: SeatSectionGroup;
  selected: string[];
  onToggle: (seatId: string) => void;
}) {
  return (
    <section className="rounded-xl border border-slate-200 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">
          {section.section} · {formatVND(section.price)}
        </h3>
        <span className="text-xs text-slate-400">{section.rows.length} rows</span>
      </div>

      <div className="space-y-1.5 overflow-x-auto">
        {section.rows.map((row) => (
          <div key={row.row} className="flex items-center gap-1.5">
            <span className="w-4 shrink-0 text-right text-xs font-medium text-slate-400">
              {row.row}
            </span>
            <div className="flex gap-1.5">
              {row.seats.map((seat) => {
                const isSelected = selected.includes(seat.id);
                const isSelectable = seat.status === TICKET_STATUS.available;
                return (
                  <button
                    key={seat.id}
                    type="button"
                    disabled={!isSelectable}
                    title={
                      isSelectable
                        ? `${seat.row}${seat.seatNumber}`
                        : `${seat.row}${seat.seatNumber} (${seat.status})`
                    }
                    onClick={() => onToggle(seat.id)}
                    className={
                      isSelected
                        ? "rounded-md bg-indigo-600 text-white"
                        : `rounded-md ${statusStyle[seat.status]}`
                    }
                  >
                    <Armchair className="h-4 w-4" />
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
