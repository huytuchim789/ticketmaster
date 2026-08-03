import { API_BASE_URL } from "@/lib/api";
import type { SeatEvent, Ticket, TicketListResponse, TicketStatus } from "@/types";

export type SeatStreamEvent =
  | { type: "snapshot"; eventId: string; items: Ticket[] }
  | { type: "seat_changed"; ticketId: string; status: TicketStatus };

export function streamUrl(eventId: string): string {
  return `${API_BASE_URL}/events/${eventId}/tickets/stream`;
}

export function parseSeatStreamEvent(e: MessageEvent): SeatStreamEvent | null {
  switch (e.type) {
    case "snapshot": {
      const data = JSON.parse(e.data) as {
        eventId: string;
        items: Ticket[];
      };
      return { type: "snapshot", eventId: data.eventId, items: data.items };
    }
    case "seat_changed": {
      const data = JSON.parse(e.data) as SeatEvent;
      return {
        type: "seat_changed",
        ticketId: data.ticketId,
        status: data.status,
      };
    }
    default:
      return null;
  }
}

export function applySeatChange(
  items: Ticket[],
  change: { ticketId: string; status: TicketStatus },
): Ticket[] {
  return items.map((ticket) =>
    ticket.id === change.ticketId ? { ...ticket, status: change.status } : ticket,
  );
}

export function snapshotToResponse(snapshot: {
  eventId: string;
  items: Ticket[];
}): TicketListResponse {
  return { items: snapshot.items, total: snapshot.items.length };
}
