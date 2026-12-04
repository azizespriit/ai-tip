"""Thread-safe token-bucket rate limiter for pipeline HTTP clients."""

from __future__ import annotations

import threading
import time


class TokenBucketRateLimiter:
    """Token-bucket algorithm with blocking acquire.

    Thread-safe.  Each :meth:`acquire` call consumes one token.  Tokens
    are refilled at a constant *rate* (tokens / second) up to *burst*
    capacity.  If the bucket is empty the caller blocks until a token
    becomes available or *timeout* is exceeded.
    """

    def __init__(self, rate: float, burst: int) -> None:
        if rate <= 0:
            raise ValueError("rate must be > 0")
        if burst < 1:
            raise ValueError("burst must be >= 1")
        self._rate = rate
        self._burst = float(burst)
        self._tokens = float(burst)
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, timeout: float = 30.0) -> bool:
        """Block until a token is available.

        Returns ``True`` when a token was consumed, ``False`` if the
        *timeout* expired first.  Never retries indefinitely.
        """
        deadline = time.monotonic() + timeout
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return True
                wait = (1.0 - self._tokens) / self._rate

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False
            time.sleep(min(wait, remaining, 0.25))

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self._burst, self._tokens + elapsed * self._rate)
        self._last_refill = now
