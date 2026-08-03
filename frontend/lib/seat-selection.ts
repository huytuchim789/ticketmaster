import type { Ticket } from "@/types";

export const MAX_SEATS_PER_BOOKING = 8;

export interface SeatRowGroup {
  row: string;
  seats: Ticket[];
}

export interface SeatSectionGroup {
  section: string;
  price: number;
  rows: SeatRowGroup[];
}

export function groupTickets(tickets: Ticket[]): SeatSectionGroup[] {
  const sections = new Map<
    string,
    { price: number; rows: Map<string, Ticket[]> }
  >();
  for (const ticket of tickets) {
    let section = sections.get(ticket.section);
    if (!section) {
      section = { price: ticket.price, rows: new Map() };
      sections.set(ticket.section, section);
    }
    const rowSeats = section.rows.get(ticket.row) ?? [];
    rowSeats.push(ticket);
    section.rows.set(ticket.row, rowSeats);
  }
  return [...sections.entries()].map(([section, group]) => ({
    section,
    price: group.price,
    rows: [...group.rows.entries()].map(([row, seats]) => ({
      row,
      seats: seats.sort(
        (a, b) => Number(a.seatNumber) - Number(b.seatNumber),
      ),
    })),
  }));
}

export function toggleSeat(
  selected: string[],
  seatId: string,
  max: number = MAX_SEATS_PER_BOOKING,
): string[] {
  if (selected.includes(seatId)) {
    return selected.filter((id) => id !== seatId);
  }
  if (selected.length >= max) return selected;
  return [...selected, seatId];
}

export function selectedTotal(tickets: Ticket[], selected: string[]): number {
  const byId = new Map(tickets.map((ticket) => [ticket.id, ticket]));
  return selected.reduce(
    (sum, id) => sum + (byId.get(id)?.price ?? 0),
    0,
  );
}
