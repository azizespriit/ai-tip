"""Lightweight heartbeat actor shared by scheduler and workers."""

from __future__ import annotations

from datetime import datetime, timezone

import dramatiq

from app.core.config import settings
from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401


@dramatiq.actor(queue_name=settings.dramatiq_heartbeat_queue)
def heartbeat_task(source: str = "scheduler") -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"[heartbeat_task] source={source} timestamp={timestamp}")
