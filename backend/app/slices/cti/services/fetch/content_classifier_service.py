"""Content-type classification for fetched artifacts.

Shared by Stage 1 (dispatch decision) and Stage 2 (extraction routing).
"""

from __future__ import annotations

import re

from app.slices.cti.enums import ContentKind

_CHALLENGE_FINGERPRINTS = (
    "/cdn-cgi/challenge-platform",
    "cf-chl-bypass",
    "cf_chl_opt",
    "window._cf_chl_opt",
    "cf-please-wait",
    "cf-turnstile",
    "challenges.cloudflare.com",
)

_PAYWALL_PATTERNS = (
    "subscription required",
    "subscriber-only",
    "members only",
    "premium content",
    "paywall",
    "sign up to read",
)

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text or ""))


class ContentClassifierService:
    """Classify raw fetched content into a ``ContentKind``."""

    def classify(
        self,
        *,
        raw_content: str | None,
        summary: str | None,
        raw_payload: dict | None,
        content_type: str | None,
    ) -> ContentKind:
        content_type_l = (content_type or "").lower()
        body = (raw_content or "").strip()
        summary_text = (summary or "").strip()

        # --- API / JSON payloads ---
        if raw_payload or "application/json" in content_type_l:
            return ContentKind.STRUCTURED_API_PAYLOAD

        body_lower = body.lower()

        # --- CDN challenge pages ---
        if body and any(fp in body_lower for fp in _CHALLENGE_FINGERPRINTS):
            if summary_text and _word_count(summary_text) >= 20:
                return ContentKind.RSS_SUMMARY_ONLY
            return ContentKind.POOR_CONTENT

        # --- Paywall detection ---
        if body and any(pw in body_lower for pw in _PAYWALL_PATTERNS):
            has_editorial_depth = _word_count(body) >= 200
            if not has_editorial_depth:
                if summary_text and _word_count(summary_text) >= 20:
                    return ContentKind.RSS_SUMMARY_ONLY
                return ContentKind.PAYWALLED_CONTENT

        # --- Short HTML snippet (RSS summary with inline tags) ---
        # RSS <description> often wraps text in <p>/<a> tags.  If the body
        # is too small to be a real article page, treat it as RSS summary.
        _STRUCTURAL_TAGS = ("<html", "<body", "<article", "<head", "<main", "<section")
        body_words = _word_count(body)
        if body and body_words < 150 and not any(t in body_lower for t in _STRUCTURAL_TAGS):
            if summary_text:
                return ContentKind.RSS_SUMMARY_ONLY

        # --- HTML article detection ---
        if body and any(t in body_lower for t in _STRUCTURAL_TAGS):
            return ContentKind.HTML_ARTICLE
        if body and any(tag in body_lower for tag in ("<p", "<div", "<h1", "<h2", "<li")):
            return ContentKind.HTML_ARTICLE

        # --- RSS summary fallback ---
        if summary_text and not body:
            return ContentKind.RSS_SUMMARY_ONLY
        if summary_text and _word_count(summary_text) >= 20:
            return ContentKind.RSS_SUMMARY_ONLY

        return ContentKind.POOR_CONTENT
