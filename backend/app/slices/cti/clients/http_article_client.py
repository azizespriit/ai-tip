"""HTTP client for article/page payload acquisition.

Uses *cloudscraper* as the primary transport to bypass Cloudflare and
common anti-bot protections while retaining full HTML extraction.
Falls back to *httpx* (HTTP/2) when cloudscraper is disabled or the
request fails for a non-Cloudflare reason.

Safety guarantees
-----------------
* Preserves the existing User-Agent / header set.
* Respects configured connect + read timeouts.
* Follows redirects.
* Never retries infinitely — single attempt per transport, then fail.
* Enforces token-bucket rate limiting before every outbound request.
"""

from __future__ import annotations

import logging

import cloudscraper
import httpx

from app.core.config import settings
from app.core.rate_limiter import TokenBucketRateLimiter

logger = logging.getLogger(__name__)


class HttpArticleClient:
    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    def __init__(self) -> None:
        self._connect_timeout = settings.cti_fetch_connect_timeout_seconds
        self._read_timeout = settings.cti_fetch_read_timeout_seconds
        self._cloudscraper_enabled = settings.cti_fetch_cloudscraper_enabled

        # --- rate limiter (shared across all fetches of this instance) ---
        self._rate_limiter = TokenBucketRateLimiter(
            rate=settings.cti_fetch_rate_limit_rps,
            burst=settings.cti_fetch_rate_limit_burst,
        )
        self._rate_limit_wait = settings.cti_fetch_rate_limit_wait_seconds

        # --- cloudscraper (primary) ---
        if self._cloudscraper_enabled:
            self._scraper = cloudscraper.create_scraper(
                browser={"browser": "chrome", "platform": "windows", "desktop": True},
            )
            self._scraper.headers.update(self.DEFAULT_HEADERS)
        else:
            self._scraper = None

        # --- httpx (fallback / non-cloudscraper mode) ---
        self._httpx_timeout = httpx.Timeout(
            connect=self._connect_timeout,
            read=self._read_timeout,
            write=self._read_timeout,
            pool=self._connect_timeout,
        )
        self._httpx_client = httpx.Client(
            timeout=self._httpx_timeout,
            follow_redirects=True,
            headers=self.DEFAULT_HEADERS,
            http2=True,
        )

    # ------------------------------------------------------------------
    # Public API — unchanged signature for backward compatibility
    # ------------------------------------------------------------------

    def fetch(self, url: str) -> tuple[int, str, dict[str, str], str]:
        """Fetch *url* and return ``(status, html, headers, final_url)``.

        Applies rate limiting, then tries cloudscraper → httpx fallback.
        """
        if not self._rate_limiter.acquire(timeout=self._rate_limit_wait):
            raise TimeoutError(
                f"Rate-limiter timeout ({self._rate_limit_wait}s) "
                f"exceeded before fetching {url}"
            )

        if self._cloudscraper_enabled and self._scraper is not None:
            try:
                return self._fetch_cloudscraper(url)
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "cloudscraper failed for %s (%s), falling back to httpx",
                    url,
                    exc,
                )

        return self._fetch_httpx(url)

    # ------------------------------------------------------------------
    # Transport implementations
    # ------------------------------------------------------------------

    def _fetch_cloudscraper(self, url: str) -> tuple[int, str, dict[str, str], str]:
        assert self._scraper is not None  # noqa: S101
        response = self._scraper.get(
            url,
            timeout=(self._connect_timeout, self._read_timeout),
            allow_redirects=True,
        )
        return (
            response.status_code,
            response.text,
            {k: v for k, v in response.headers.items()},
            str(response.url),
        )

    def _fetch_httpx(self, url: str) -> tuple[int, str, dict[str, str], str]:
        response = self._httpx_client.get(url)
        return (
            response.status_code,
            response.text,
            dict(response.headers),
            str(response.url),
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        self._httpx_client.close()
        if self._scraper is not None:
            self._scraper.close()

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:  # noqa: BLE001
            return None
