import type { Event, Performer, Venue } from "@/types";

export interface SeatSectionConfig {
  name: string;
  price: number;
  rows: number;
  seatsPerRow: number;
}

export interface SeatMapConfig {
  sections: SeatSectionConfig[];
}

const date = (daysFromNow: number, hour = 19) => {
  const d = new Date();
  d.setDate(d.getDate() + daysFromNow);
  d.setHours(hour, 0, 0, 0);
  return d.toISOString();
};

export const venues: Venue[] = [
  {
    id: "6f0f25c2-6f8e-4b4e-a4f4-2f2a1f1f1f1a",
    name: "Tan Binh Convention Center",
    address: "1 Hoang Van Thu",
    city: "Ho Chi Minh City",
    state: null,
    capacity: 2000,
  },
  {
    id: "7a1b2c3d-1111-4b4e-a4f4-2f2a1f1f1f1b",
    name: "Lan Anh Stadium",
    address: "56 Hoang Van Thu",
    city: "Ho Chi Minh City",
    state: null,
    capacity: 5000,
  },
  {
    id: "8a1b2c3d-2222-4b4e-a4f4-2f2a1f1f1f1c",
    name: "Hanoi Opera House",
    address: "1 Trang Tien",
    city: "Hanoi",
    state: null,
    capacity: 600,
  },
];

export const venueSeatMaps: Record<string, SeatMapConfig> = {
  [venues[0].id]: {
    sections: [
      { name: "VIP", price: 2500000, rows: 4, seatsPerRow: 20 },
      { name: "A", price: 1500000, rows: 6, seatsPerRow: 24 },
      { name: "B", price: 800000, rows: 8, seatsPerRow: 30 },
    ],
  },
  [venues[1].id]: {
    sections: [
      { name: "VIP", price: 3500000, rows: 6, seatsPerRow: 24 },
      { name: "A", price: 2000000, rows: 10, seatsPerRow: 30 },
      { name: "B", price: 1200000, rows: 12, seatsPerRow: 40 },
    ],
  },
  [venues[2].id]: {
    sections: [
      { name: "VIP", price: 4000000, rows: 4, seatsPerRow: 12 },
      { name: "A", price: 2500000, rows: 6, seatsPerRow: 16 },
      { name: "B", price: 1500000, rows: 8, seatsPerRow: 20 },
    ],
  },
};

export const performers: Performer[] = [
  { id: "a0000000-0000-0000-0000-000000000001", name: "Son Tung M-TP", genre: "V-Pop", description: "Vietnam's biggest pop star." },
  { id: "a0000000-0000-0000-0000-000000000002", name: "Den Vau", genre: "Hip-Hop", description: "Legendary rapper from Hanoi." },
  { id: "a0000000-0000-0000-0000-000000000003", name: "My Tam", genre: "V-Pop", description: "Queen of Vietnamese pop." },
  { id: "a0000000-0000-0000-0000-000000000004", name: "Coldplay", genre: "Rock", description: "British rock band." },
  { id: "a0000000-0000-0000-0000-000000000005", name: "Bich Phuong", genre: "V-Pop", description: "Singer-songwriter from Hanoi." },
  { id: "a0000000-0000-0000-0000-000000000006", name: "Suboi", genre: "Hip-Hop", description: "Vietnam's first female rapper." },
];

export const events: Event[] = [
  {
    id: "e0000000-0000-0000-0000-000000000001",
    venueId: venues[0].id,
    name: "Sky Tour 2026",
    description: "Son Tung M-TP brings his biggest tour ever to Saigon with 20 songs.",
    startDate: date(14, 19),
    endDate: date(14, 22),
    status: "active",
    venue: venues[0],
    performers: [performers[0]],
  },
  {
    id: "e0000000-0000-0000-0000-000000000002",
    venueId: venues[1].id,
    name: "Den Vau Live: Tri Thuc Me Di",
    description: "A night of hip-hop poetry with one of Vietnam's greatest rappers.",
    startDate: date(21, 20),
    endDate: date(21, 23),
    status: "active",
    venue: venues[1],
    performers: [performers[1], performers[5]],
  },
  {
    id: "e0000000-0000-0000-0000-000000000003",
    venueId: venues[2].id,
    name: "My Tam — 25 Years of Love",
    description: "Anniversary concert celebrating 25 years of My Tam's music career.",
    startDate: date(7, 20),
    endDate: date(7, 22),
    status: "active",
    venue: venues[2],
    performers: [performers[2]],
  },
  {
    id: "e0000000-0000-0000-0000-000000000004",
    venueId: venues[1].id,
    name: "Coldplay: Music of the Spheres",
    description: "The global phenomenon finally lands in Vietnam.",
    startDate: date(35, 19),
    endDate: date(35, 22),
    status: "sold_out",
    venue: venues[1],
    performers: [performers[3]],
  },
  {
    id: "e0000000-0000-0000-0000-000000000005",
    venueId: venues[0].id,
    name: "Bich Phuong Acoustic Night",
    description: "An intimate acoustic set with Bich Phuong.",
    startDate: date(3, 20),
    endDate: date(3, 22),
    status: "active",
    venue: venues[0],
    performers: [performers[4]],
  },
  {
    id: "e0000000-0000-0000-0000-000000000006",
    venueId: venues[2].id,
    name: "Classical Gala: Hanoi Symphony",
    description: "A grand classical evening with the Hanoi Symphony Orchestra.",
    startDate: date(28, 19),
    endDate: date(28, 21),
    status: "active",
    venue: venues[2],
    performers: [],
  },
];
