import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { eventTicketsKey } from "@/hooks/useEventTickets";
import {
  applySeatChange,
  parseSeatStreamEvent,
  snapshotToResponse,
  streamUrl,
} from "@/lib/seat-stream";
import type { TicketListResponse } from "@/types";

export function useSeatStream(eventId: string | null) {
  const queryClient = useQueryClient();
  const [live, setLive] = useState(false);
  const eventIdRef = useRef(eventId ?? "");
  eventIdRef.current = eventId ?? "";

  useEffect(() => {
    if (!eventId) {
      setLive(false);
      return;
    }
    let source: EventSource | null = null;
    let closed = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let pollTimer: ReturnType<typeof setInterval> | null = null;

    const stopPolling = () => {
      if (pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
    };

    const connect = () => {
      source = new EventSource(streamUrl(eventIdRef.current));

      source.addEventListener("snapshot", (e) => {
        const parsed = parseSeatStreamEvent(e);
        if (!parsed || parsed.type !== "snapshot") return;
        queryClient.setQueryData(
          eventTicketsKey(eventIdRef.current),
          snapshotToResponse(parsed),
        );
        setLive(true);
        stopPolling();
      });

      source.addEventListener("seat_changed", (e) => {
        const parsed = parseSeatStreamEvent(e);
        if (!parsed || parsed.type !== "seat_changed") return;
        queryClient.setQueryData<TicketListResponse>(
          eventTicketsKey(eventIdRef.current),
          (old) => {
            if (!old) return old;
            return { ...old, items: applySeatChange(old.items, parsed) };
          },
        );
      });

      source.onopen = () => setLive(true);

      source.onerror = () => {
        source?.close();
        source = null;
        setLive(false);
        if (closed) return;
        reconnectTimer = setTimeout(connect, 3000);
        if (!pollTimer) {
          pollTimer = setInterval(() => {
            void queryClient.refetchQueries({
              queryKey: eventTicketsKey(eventIdRef.current),
            });
          }, 5000);
        }
      };
    };

    connect();

    return () => {
      closed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      stopPolling();
      source?.close();
    };
  }, [eventId, queryClient]);

  return { live };
}
