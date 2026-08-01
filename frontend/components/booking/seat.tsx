"use client";

import { cn } from "@/lib/utils";
import type { Seat, SeatStatus } from "@/types";
import { useSeatSelection } from "@/stores/seat-selection";

const statusStyles: Record<SeatStatus, string> = {
  available: "bg-slate-200 text-slate-400 hover:bg-indigo-500 hover:text-white",
  reserved: "bg-amber-200 text-amber-400 cursor-not-allowed",
  booked: "bg-slate-400 text-slate-500 cursor-not-allowed",
};

export function Seat({
  seat,
  seatStatus,
}: {
  seat: Seat;
  seatStatus: SeatStatus;
}) {
  const { selectedSeats, selectSeat, deselectSeat } = useSeatSelection();
  const selected = Boolean(selectedSeats[seat.id]);
  const disabled = seatStatus !== "available";

  const handleClick = () => {
    if (disabled) return;
    if (selected) {
      deselectSeat(seat.id);
    } else {
      selectSeat({ ...seat, status: "available" });
    }
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={disabled}
      aria-label={`Section ${seat.section}, row ${seat.row}, seat ${seat.seatNumber}`}
      className={cn(
        "flex h-7 w-7 items-center justify-center rounded-t-lg text-[10px] font-medium transition-colors",
        statusStyles[seatStatus],
        selected && "bg-indigo-600 text-white hover:bg-indigo-600",
      )}
    >
      {seat.seatNumber}
    </button>
  );
}
