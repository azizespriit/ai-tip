"""Shuffle integration router.

Endpoints:
  POST /api/v1/shuffle/metrics  – receives Shuffle workflow payloads
  GET  /api/v1/shuffle/events   – SSE stream of live events
  GET  /api/v1/shuffle/history  – recent events (REST fallback)
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.core.db.session import AsyncSessionLocal
from . import store
from .models import ShuffleEvent
from .schemas import ShuffleWebhookPayload

router = APIRouter(prefix="/api/v1/shuffle", tags=["shuffle"])
logger = structlog.get_logger(__name__)


def _json_structure(value: Any, *, depth: int = 0, max_depth: int = 6) -> Any:
    """Return a compact structural view of a JSON-like object."""
    if depth >= max_depth:
        return "<max_depth>"

    if isinstance(value, dict):
        return {key: _json_structure(inner, depth=depth + 1, max_depth=max_depth) for key, inner in value.items()}

    if isinstance(value, list):
        if not value:
            return {"type": "array", "length": 0, "sample": []}
        sample = [_json_structure(item, depth=depth + 1, max_depth=max_depth) for item in value[:3]]
        return {"type": "array", "length": len(value), "sample": sample}

    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    return type(value).__name__


async def _get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


@router.post("/metrics", status_code=202)
async def receive_metrics(
    payload: ShuffleWebhookPayload,
    db: AsyncSession = Depends(_get_db),
) -> dict:
    """Accept a Shuffle workflow execution payload, persist to DB and broadcast."""
    raw = payload.model_dump(by_alias=True, exclude_none=True)
    structure = _json_structure(raw)
    logger.info("shuffle_webhook_structure", structure=structure)
    logger.info(
        "shuffle_webhook_structure_pretty",
        structure_pretty="\n" + json.dumps(structure, indent=2, ensure_ascii=True),
    )
    logger.info("shuffle_webhook_payload_values", payload=raw)
    logger.info(
        "shuffle_webhook_payload_values_pretty",
        payload_pretty="\n" + json.dumps(raw, indent=2, ensure_ascii=True, default=str),
    )

    # Extract minimum scalar attributes for indexed columns.
    # Priority: $exec shape → alert shape → malware/endpoint scan shape.
    exec_data = payload.exec
    alert_data = payload.alert

    if exec_data:
        watch_id = exec_data.watch_id
        triggered_time = exec_data.triggered_time
        threshold = exec_data.threshold
        window = exec_data.window
        alert_count = (
            sum(a.count for a in exec_data.alerts) if exec_data.alerts else None
        )
    elif alert_data:
        watch_id = alert_data.rule_id
        triggered_time = alert_data.timestamp
        threshold = None
        window = None
        alert_count = None
    elif payload.malware_signature or payload.ip_addresses:
        watch_id = payload.malware_signature or f"{len(payload.ip_addresses or [])} IPs"
        triggered_time = None
        threshold = None
        window = None
        alert_count = len(payload.ip_addresses) if payload.ip_addresses else None
    else:
        watch_id = None
        triggered_time = None
        threshold = None
        window = None
        alert_count = None

    db_event = ShuffleEvent(
        watch_id=watch_id,
        triggered_time=triggered_time,
        alert_count=alert_count,
        threshold=threshold,
        window=window,
        payload=raw,
    )
    db.add(db_event)
    await db.commit()
    await db.refresh(db_event)

    # Also keep in-memory store for SSE broadcast (use db UUID so ids are consistent)
    in_mem_event = store.store_event(raw, event_id=str(db_event.id))
    return {"accepted": True, "event_id": str(db_event.id), "seq": in_mem_event["id"]}


@router.get("/history")
async def get_history(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(_get_db),
) -> list:
    """Return the last *limit* received events from the database (newest first)."""
    result = await db.execute(
        select(ShuffleEvent)
        .order_by(ShuffleEvent.received_at.desc())
        .limit(limit)
    )
    rows = result.scalars().all()
    return [
        {
            "id": str(row.id),
            "received_at": row.received_at.isoformat(),
            "watch_id": row.watch_id,
            "triggered_time": row.triggered_time,
            "alert_count": row.alert_count,
            "threshold": row.threshold,
            "window": row.window,
            "payload": row.payload,
        }
        for row in rows
    ]


@router.get("/events")
async def sse_events(request: Request) -> StreamingResponse:
    """Server-Sent Events stream – pushes new Shuffle events in real time."""

    async def event_generator() -> AsyncGenerator[str, None]:
        q = store.subscribe()
        try:
            # Replay last 50 events from the database on connect
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(ShuffleEvent)
                    .order_by(ShuffleEvent.received_at.asc())
                    .limit(50)
                )
                past_rows = result.scalars().all()
            for row in past_rows:
                ev = {
                    "id": str(row.id),
                    "received_at": row.received_at.isoformat(),
                    "watch_id": row.watch_id,
                    "triggered_time": row.triggered_time,
                    "alert_count": row.alert_count,
                    "threshold": row.threshold,
                    "window": row.window,
                    "payload": row.payload,
                }
                yield f"data: {json.dumps(ev, default=str)}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    # Heartbeat to keep the connection alive
                    yield ": ping\n\n"
        finally:
            store.unsubscribe(q)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
