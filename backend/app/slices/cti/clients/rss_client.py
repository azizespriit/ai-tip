"""Thin RSS fetch client wrapper.

Uses cloudscraper to fetch the raw XML payload (bypasses CDN/anti-bot
protections on RSS endpoints) and then hands it to ``feedparser`` for
structured parsing.  Falls back to ``feedparser``'s built-in fetcher
when cloudscraper is unavailable or fails.

Rate-limited via the shared fetch token bucket to avoid hammering
feed sources.
"""

from __future__ import annotations

import logging

import cloudscraper
import feedparser

from app.core.config import settings
from app.core.rate_limiter import TokenBucketRateLimiter

logger = logging.getLogger(__name__)

_rss_rate_limiter = TokenBucketRateLimiter(
    rate=settings.cti_fetch_rate_limit_rps,
    burst=settings.cti_fetch_rate_limit_burst,
)


class RssClient:
    def __init__(self) -> None:
        self._connect_timeout = settings.cti_fetch_connect_timeout_seconds
        self._read_timeout = settings.cti_fetch_read_timeout_seconds
        self._cloudscraper_enabled = settings.cti_fetch_cloudscraper_enabled

        if self._cloudscraper_enabled:
            self._scraper = cloudscraper.create_scraper(
                browser={
                    "browser": "chrome",
                    "platform": "windows",
                    "desktop": True,
                },
            )
        else:
            self._scraper = None

    def fetch(self, url: str):
        if not _rss_rate_limiter.acquire(
            timeout=settings.cti_fetch_rate_limit_wait_seconds,
        ):
            raise TimeoutError(
                f"RSS rate-limiter timeout exceeded for {url}"
            )

        if self._cloudscraper_enabled and self._scraper is not None:
            try:
                return self._fetch_via_cloudscraper(url)
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "cloudscraper RSS fetch failed for %s (%s), "
                    "falling back to feedparser",
                    url,
                    exc,
                )

        return feedparser.parse(url)

    def _fetch_via_cloudscraper(self, url: str):
        response = self._scraper.get(
            url,
            timeout=(self._connect_timeout, self._read_timeout),
            allow_redirects=True,
        )
        response.raise_for_status()
        return feedparser.parse(response.text)

    def close(self) -> None:
        if self._scraper is not None:
            self._scraper.close()
