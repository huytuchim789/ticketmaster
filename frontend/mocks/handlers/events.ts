import { HttpResponse } from "msw";
import { events } from "../data";
import { getEventTickets } from "../db";
import { http } from "./http";
import { HTTP_STATUS } from "@/lib/constants";

export const eventsHandlers = [
  http.get("/events", ({ query }) => {
    const search = query.get("search")?.toLowerCase() ?? "";
    const genre = query.get("genre")?.toLowerCase() ?? "";
    const from = query.get("from") ?? undefined;
    const to = query.get("to") ?? undefined;
    const page = Number(query.get("page") ?? "1") || 1;
    const limit = Number(query.get("limit") ?? "12") || 12;

    let items = events;

    if (search) {
      items = items
        .filter(
          (e) =>
            e.name.toLowerCase().includes(search) ||
            e.description.toLowerCase().includes(search) ||
            e.performers.some((p) =>
              p.name.toLowerCase().split(/[\s-]+/).includes(search),
            ),
        )
        .sort((a, b) => {
          const score = (e: (typeof events)[number]) => {
            const hay = `${e.name} ${e.description}`.toLowerCase();
            let s = hay.includes(`${search} `) || hay.includes(` ${search}`)
              ? 2
              : hay.includes(search)
                ? 1
                : 0;
            if (e.performers.some((p) => p.name.toLowerCase().includes(search))) s += 1;
            return s;
          };
          return score(b) - score(a) || 
            new Date(a.startDate).getTime() - new Date(b.startDate).getTime();
        });
    }
    if (genre) {
      items = items.filter((e) =>
        e.performers.some((p) => p.genre.toLowerCase() === genre),
      );
    }
    if (from) {
      items = items.filter((e) => e.startDate >= new Date(from).toISOString());
    }
    if (to) {
      items = items.filter((e) => e.endDate <= new Date(to).toISOString());
    }

    items = items.slice().sort(
      (a, b) => new Date(a.startDate).getTime() - new Date(b.startDate).getTime(),
    );

    const total = items.length;
    const start = (page - 1) * limit;
    const paged = items.slice(start, start + limit);
    const hasMore = total > page * limit;

    return HttpResponse.json({ items: paged, total, page, limit, hasMore });
  }),

  http.get("/events/{eventId}", ({ params }) => {
    const event = events.find((e) => e.id === params.eventId);
    if (!event) {
      return HttpResponse.json({ detail: "Event not found." }, { status: HTTP_STATUS.NOT_FOUND });
    }
    return HttpResponse.json(event);
  }),

  http.get("/events/{eventId}/tickets", ({ params, query }) => {
    const event = events.find((e) => e.id === params.eventId);
    if (!event) {
      return HttpResponse.json({ detail: "Event not found." }, { status: HTTP_STATUS.NOT_FOUND });
    }
    const section = query.get("section") ?? undefined;
    const items = getEventTickets(event.id, section);
    return HttpResponse.json({ items, total: items.length });
  }),
];
