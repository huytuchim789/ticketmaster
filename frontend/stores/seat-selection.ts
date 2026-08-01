import { create } from "zustand";
import type { Seat } from "@/types";

interface SeatSelectionState {
  selectedSeats: Record<string, Seat>;
  selectSeat: (seat: Seat) => void;
  deselectSeat: (seatId: string) => void;
  clear: () => void;
}

export const useSeatSelection = create<SeatSelectionState>((set) => ({
  selectedSeats: {},

  selectSeat: (seat) =>
    set((state) => ({
      selectedSeats: { ...state.selectedSeats, [seat.id]: seat },
    })),

  deselectSeat: (seatId) =>
    set((state) => {
      const next = { ...state.selectedSeats };
      delete next[seatId];
      return { selectedSeats: next };
    }),

  clear: () => set({ selectedSeats: {} }),
}));
