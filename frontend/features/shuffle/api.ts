import type { ShuffleEvent } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function fetchShuffleHistory(limit = 50): Promise<ShuffleEvent[]> {
  const res = await fetch(`${BASE}/shuffle/history?limit=${limit}`, {
    credentials: "include",
  });
  if (!res.ok)
    throw new Error(`Failed to fetch shuffle history: ${res.status}`);
  return res.json();
}

export function createShuffleSSE(): EventSource {
  return new EventSource(`${BASE}/shuffle/events`, { withCredentials: true });
}
