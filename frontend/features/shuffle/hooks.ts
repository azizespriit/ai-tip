"use client";

import { useEffect, useRef, useState } from "react";
import { fetchShuffleHistory, createShuffleSSE } from "./api";
import type { ShuffleEvent } from "./types";

export function useShuffleEvents() {
  const [events, setEvents] = useState<ShuffleEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    // Load history first
    fetchShuffleHistory(50)
      .then((data) => setEvents(data))
      .catch((err) => setError(String(err)));

    // Open SSE stream
    const es = createShuffleSSE();
    esRef.current = es;

    es.onopen = () => {
      setConnected(true);
      setError(null);
    };

    es.onmessage = (e) => {
      try {
        const ev: ShuffleEvent = JSON.parse(e.data);
        setEvents((prev) => {
          // Avoid duplicate inserts from the replay-on-connect batch
          if (prev.some((p) => p.id === ev.id)) return prev;
          return [ev, ...prev].slice(0, 200);
        });
      } catch {
        // ignore malformed frames
      }
    };

    es.onerror = () => {
      setConnected(false);
      setError("SSE connection lost – retrying…");
    };

    return () => {
      es.close();
      esRef.current = null;
    };
  }, []);

  return { events, connected, error };
}
