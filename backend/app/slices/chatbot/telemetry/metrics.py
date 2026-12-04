"""Lightweight in-process telemetry counters."""

from __future__ import annotations

from collections import Counter
from threading import Lock


class ChatbotMetrics:
    _counter = Counter()
    _lock = Lock()

    @classmethod
    def incr(cls, key: str, amount: int = 1) -> None:
        with cls._lock:
            cls._counter[key] += amount

    @classmethod
    def snapshot(cls) -> dict[str, int]:
        with cls._lock:
            return dict(cls._counter)
