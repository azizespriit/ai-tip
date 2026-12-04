"""Fetch full article pages and perform basic quality validation."""

from __future__ import annotations

import re

from app.slices.cti.clients import HttpArticleClient
from app.slices.cti.dto.fetch_dto import PageFetchResult
from app.slices.cti.enums import RejectionReason


ANTI_BOT_PATTERNS = (
    "captcha",
    "cloudflare",
    "cf-chl",
    "/cdn-cgi/challenge-platform",
    "access denied",
    "verify you are human",
    "attention required",
    "just a moment",
    "please enable javascript and cookies",
    "bot protection",
    "automated queries",
    "request blocked",
)
LOGIN_GATE_PATTERNS = (
    "login required",
    "log in to continue",
    "sign in to continue",
    "subscription required",
    "subscriber-only",
    "members only",
)
ANTI_BOT_STATUS_CODES = {401, 403}
RATE_LIMIT_STATUS = 429

_CHALLENGE_PAGE_FINGERPRINTS = (
    "/cdn-cgi/challenge-platform",
    "cf-chl-bypass",
    "cf_chl_opt",
    "window._cf_chl_opt",
    "cf-please-wait",
    "cf-turnstile",
    "challenges.cloudflare.com",
)

_RE_INVISIBLE_BLOCKS = re.compile(
    r"<\s*(script|style|noscript)[^>]*>.*?</\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_RE_TAGS = re.compile(r"<[^>]+>")
_RE_WHITESPACE = re.compile(r"\s+")


def _is_probably_editorial(html: str, min_words: int = 80) -> bool:
    stripped = _RE_INVISIBLE_BLOCKS.sub(" ", html)
    text = _RE_TAGS.sub(" ", stripped)
    text = _RE_WHITESPACE.sub(" ", text).strip()
    return len(text.split()) >= min_words


def _is_challenge_page(lowered_html: str) -> bool:
    return any(fp in lowered_html for fp in _CHALLENGE_PAGE_FINGERPRINTS)


def _parse_retry_after(headers: dict) -> int | None:
    value = headers.get("retry-after") or headers.get("Retry-After")
    if not value:
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


class ArticlePageFetchService:
    def __init__(self, client: HttpArticleClient) -> None:
        self.client = client

    def fetch_page(self, url: str) -> PageFetchResult:
        try:
            status_code, html, headers, final_url = self.client.fetch(url)
        except TimeoutError:
            return PageFetchResult(
                success=False,
                http_status=None,
                rejection_reason=RejectionReason.TIMEOUT,
                detector="timeout",
            )
        except Exception:  # noqa: BLE001
            return PageFetchResult(
                success=False,
                http_status=None,
                rejection_reason=RejectionReason.EMPTY_PAYLOAD,
                detector="fetch_exception",
            )

        lowered = html.lower()

        if not html.strip():
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.EMPTY_PAYLOAD,
                detector="empty_body",
            )

        # Rate limited
        if status_code == RATE_LIMIT_STATUS:
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.RATE_LIMITED,
                detector="http_429",
                retry_after_seconds=_parse_retry_after(headers),
            )

        # CDN challenge
        if _is_challenge_page(lowered):
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.BOT_BLOCK_DETECTED,
                detector="challenge_fingerprint",
                matched_patterns=[fp for fp in _CHALLENGE_PAGE_FINGERPRINTS if fp in lowered],
            )

        is_editorial = _is_probably_editorial(html)

        # Anti-bot status codes
        if status_code in ANTI_BOT_STATUS_CODES and not is_editorial:
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.ANTI_BOT_OR_LOGIN_PAGE,
                detector="status_code",
            )

        # Anti-bot / login gate patterns
        matched_anti_bot = [p for p in ANTI_BOT_PATTERNS if p in lowered]
        matched_login_gate = [p for p in LOGIN_GATE_PATTERNS if p in lowered]
        if (matched_anti_bot or matched_login_gate) and not is_editorial:
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.ANTI_BOT_OR_LOGIN_PAGE,
                detector="pattern",
                matched_patterns=matched_anti_bot + matched_login_gate,
            )

        # Not enough editorial content
        if not is_editorial:
            return PageFetchResult(
                success=False,
                http_status=status_code,
                rejection_reason=RejectionReason.UNSUPPORTED_CONTENT_KIND,
                detector="low_editorial",
            )

        return PageFetchResult(
            success=True,
            raw_content=html,
            raw_url=final_url,
            content_type=headers.get("content-type", "text/html"),
            http_status=status_code,
        )
