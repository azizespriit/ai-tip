"""Client for EPSS score feed.

Uses cloudscraper as primary transport with httpx fallback.
Rate-limited via a shared enrichment token bucket.
"""

from __future__ import annotations

import logging

import cloudscraper
import httpx

from app.core.config import settings
from app.core.rate_limiter import TokenBucketRateLimiter

logger = logging.getLogger(__name__)

_epss_rate_limiter = TokenBucketRateLimiter(
    rate=settings.cti_enrich_rate_limit_rps,
    burst=settings.cti_enrich_rate_limit_burst,
)


class EpssClient:
    def __init__(self) -> None:
        self._connect_timeout = settings.cti_fetch_connect_timeout_seconds
        self._read_timeout = settings.cti_fetch_read_timeout_seconds

        self._scraper = cloudscraper.create_scraper(
            browser={"browser": "chrome", "platform": "windows", "desktop": True},
        )

    def fetch(self, url: str) -> tuple[int, dict]:
        if not _epss_rate_limiter.acquire(
            timeout=settings.cti_enrich_rate_limit_wait_seconds,
        ):
            raise TimeoutError("EPSS rate-limiter timeout exceeded")

        try:
            return self._fetch_cloudscraper(url)
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "cloudscraper failed for EPSS %s (%s), falling back to httpx",
                url,
                exc,
            )
            return self._fetch_httpx(url)

    def _fetch_cloudscraper(self, url: str) -> tuple[int, dict]:
        response = self._scraper.get(
            url,
            timeout=(self._connect_timeout, self._read_timeout),
            allow_redirects=True,
        )
        response.raise_for_status()
        return response.status_code, response.json()

    def _fetch_httpx(self, url: str) -> tuple[int, dict]:
        timeout = httpx.Timeout(
            connect=self._connect_timeout,
            read=self._read_timeout,
            write=self._read_timeout,
            pool=self._connect_timeout,
        )
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()
            return response.status_code, response.json()

    def close(self) -> None:
        self._scraper.close()
