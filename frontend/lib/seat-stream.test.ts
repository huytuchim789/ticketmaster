import { describe, expect, it } from "vitest";

import {
  applySeatChange,
  parseSeatStreamEvent,
  snapshotToResponse,
  streamUrl,
} from "@/lib/seat-stream";
import type { Ticket } from "@/types";

function makeTicket(id: string, status: Ticket["status"] = "available"): Ticket {
  return {
    id,
    eventId: "evt-1",
    section: "VIP",
    row: "A",
    seatNumber: "1",
    price: 1000,
    status,
  };
}

describe("streamUrl", () => {
  it("builds the SSE endpoint for an event", () => {
    expect(streamUrl("evt-1")).toBe(
      `${process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1"}/events/evt-1/tickets/stream`,
    );
  });
});

describe("parseSeatStreamEvent", () => {
  it("parses a snapshot event", () => {
    const items = [makeTicket("t1")];
    const event = parseSeatStreamEvent(
      new MessageEvent("snapshot", {
        data: JSON.stringify({ eventId: "evt-1", items }),
      }),
    );
    expect(event).toEqual({ type: "snapshot", eventId: "evt-1", items });
  });

  it("parses a seat_changed event", () => {
    const event = parseSeatStreamEvent(
      new MessageEvent("seat_changed", {
        data: JSON.stringify({ ticketId: "t1", status: "reserved" }),
      }),
    );
    expect(event).toEqual({ type: "seat_changed", ticketId: "t1", status: "reserved" });
  });

  it("returns null for unknown events", () => {
    expect(parseSeatStreamEvent(new MessageEvent("ping", { data: ": ping" }))).toBeNull();
  });

  it("throws on invalid JSON payloads", () => {
    expect(() =>
      parseSeatStreamEvent(new MessageEvent("snapshot", { data: "not json" })),
    ).toThrow();
  });
});

describe("applySeatChange", () => {
  it("updates the matching ticket status immutably", () => {
    const items = [makeTicket("t1"), makeTicket("t2")];
    const next = applySeatChange(items, { ticketId: "t2", status: "sold" });
    expect(next[0]).toBe(items[0]);
    expect(next[1]).not.toBe(items[1]);
    expect(next[1].status).toBe("sold");
    expect(items[1].status).toBe("available");
  });

  it("keeps unrelated tickets untouched", () => {
    const items = [makeTicket("t1")];
    const next = applySeatChange(items, { ticketId: "missing", status: "sold" });
    expect(next).toEqual(items);
  });
});

describe("snapshotToResponse", () => {
  it("builds a TicketListResponse from a snapshot", () => {
    const items = [makeTicket("t1")];
    expect(snapshotToResponse({ eventId: "evt-1", items })).toEqual({
      items,
      total: 1,
    });
  });
});
