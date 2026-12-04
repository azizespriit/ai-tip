"""In-memory store + SSE broadcast for Shuffle webhook events."""

from __future__ import annotations

import asyncio
import json
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List

_MAX_EVENTS = 200

_events: Deque[Dict[str, Any]] = deque(maxlen=_MAX_EVENTS)
_subscriber_queues: List[asyncio.Queue] = []
_event_counter = 0


def store_event(payload: dict, *, event_id: str | None = None) -> Dict[str, Any]:
    """Persist event in memory and broadcast to all SSE subscribers."""
    global _event_counter
    _event_counter += 1
    event = {
        "id": event_id if event_id is not None else str(_event_counter),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }
    _events.append(event)
    _broadcast(event)
    return event


def get_events(limit: int = 50) -> List[Dict[str, Any]]:
    """Return the latest *limit* events (newest first)."""
    return list(reversed(list(_events)))[:limit]


def _broadcast(event: Dict[str, Any]) -> None:
    dead: List[asyncio.Queue] = []
    for q in _subscriber_queues:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            dead.append(q)
    for q in dead:
        _subscriber_queues.remove(q)


def subscribe() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subscriber_queues.append(q)
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    try:
        _subscriber_queues.remove(q)
    except ValueError:
        pass
