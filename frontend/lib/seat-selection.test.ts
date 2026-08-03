import { describe, expect, it } from "vitest";

import type { Ticket } from "@/types";

import {
  groupTickets,
  MAX_SEATS_PER_BOOKING,
  selectedTotal,
  toggleSeat,
} from "./seat-selection";

function ticket(
  id: string,
  section: string,
  row: string,
  seatNumber: string,
  price: number,
): Ticket {
  return {
    id,
    eventId: "event-1",
    section,
    row,
    seatNumber,
    price,
    status: "available",
  };
}

describe("groupTickets", () => {
  it("groups tickets by section and row, preserving section order", () => {
    const tickets = [
      ticket("s1", "VIP", "A", "1", 100),
      ticket("s2", "VIP", "A", "2", 100),
      ticket("s3", "VIP", "B", "1", 100),
      ticket("s4", "A", "A", "1", 50),
    ];
    const groups = groupTickets(tickets);

    expect(groups).toHaveLength(2);
    expect(groups[0].section).toBe("VIP");
    expect(groups[0].price).toBe(100);
    expect(groups[0].rows).toHaveLength(2);
    expect(groups[0].rows[0].row).toBe("A");
    expect(groups[0].rows[0].seats.map((s) => s.id)).toEqual(["s1", "s2"]);
    expect(groups[1].section).toBe("A");
  });

  it("sorts seats within a row by seat number", () => {
    const tickets = [
      ticket("a", "A", "B", "10", 50),
      ticket("b", "A", "B", "2", 50),
      ticket("c", "A", "B", "1", 50),
    ];
    const [group] = groupTickets(tickets);
    expect(group.rows[0].seats.map((s) => s.seatNumber)).toEqual(["1", "2", "10"]);
  });
});

describe("toggleSeat", () => {
  it("adds a seat when not selected", () => {
    expect(toggleSeat([], "s1")).toEqual(["s1"]);
  });

  it("removes a seat when already selected", () => {
    expect(toggleSeat(["s1", "s2"], "s1")).toEqual(["s2"]);
  });

  it("ignores a new seat when the max is reached", () => {
    const selected = Array.from({ length: MAX_SEATS_PER_BOOKING }, (_, i) => `s${i}`);
    expect(toggleSeat(selected, "beyond")).toEqual(selected);
  });

  it("still allows removing a seat at the max", () => {
    const selected = Array.from({ length: MAX_SEATS_PER_BOOKING }, (_, i) => `s${i}`);
    const next = toggleSeat(selected, "s0");
    expect(next).toHaveLength(MAX_SEATS_PER_BOOKING - 1);
  });
});

describe("selectedTotal", () => {
  it("sums the price of selected seats", () => {
    const tickets = [
      ticket("s1", "VIP", "A", "1", 100),
      ticket("s2", "VIP", "A", "2", 200),
    ];
    expect(selectedTotal(tickets, ["s1", "s2"])).toBe(300);
  });

  it("ignores unknown seat ids", () => {
    const tickets = [ticket("s1", "VIP", "A", "1", 100)];
    expect(selectedTotal(tickets, ["s1", "missing"])).toBe(100);
  });

  it("returns zero for no selection", () => {
    expect(selectedTotal([ticket("s1", "VIP", "A", "1", 100)], [])).toBe(0);
  });
});
