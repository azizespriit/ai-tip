"""Client for NVD CVE API enrichment.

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

# Module-level rate limiter shared across NvdClient instances so
# concurrent workers respect a single NVD request budget.
_nvd_rate_limiter = TokenBucketRateLimiter(
    rate=settings.cti_enrich_rate_limit_rps,
    burst=settings.cti_enrich_rate_limit_burst,
)


class NvdClient:
    def __init__(self) -> None:
        self._connect_timeout = settings.cti_fetch_connect_timeout_seconds
        self._read_timeout = settings.cti_fetch_read_timeout_seconds
        self.base_url = settings.nvd_api_url.rstrip("/")
        self.api_key = (settings.nvd_api_key or "").strip() or None

        self._scraper = cloudscraper.create_scraper(
            browser={"browser": "chrome", "platform": "windows", "desktop": True},
        )

    def fetch_cve(self, *, cve_id: str) -> tuple[int, dict]:
        if not _nvd_rate_limiter.acquire(
            timeout=settings.cti_enrich_rate_limit_wait_seconds,
        ):
            raise TimeoutError("NVD rate-limiter timeout exceeded")

        params = {"cveId": cve_id}
        headers = {"apiKey": self.api_key} if self.api_key else {}

        try:
            return self._fetch_cloudscraper(params, headers)
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "cloudscraper failed for NVD CVE %s (%s), falling back to httpx",
                cve_id,
                exc,
            )
            return self._fetch_httpx(params, headers)

    def _fetch_cloudscraper(
        self,
        params: dict,
        headers: dict,
    ) -> tuple[int, dict]:
        response = self._scraper.get(
            self.base_url,
            params=params,
            headers=headers,
            timeout=(self._connect_timeout, self._read_timeout),
            allow_redirects=True,
        )
        response.raise_for_status()
        return response.status_code, response.json()

    def _fetch_httpx(
        self,
        params: dict,
        headers: dict,
    ) -> tuple[int, dict]:
        timeout = httpx.Timeout(
            connect=self._connect_timeout,
            read=self._read_timeout,
            write=self._read_timeout,
            pool=self._connect_timeout,
        )
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            response = client.get(
                self.base_url,
                params=params,
                headers=headers or None,
            )
            response.raise_for_status()
            return response.status_code, response.json()

    def close(self) -> None:
        self._scraper.close()
