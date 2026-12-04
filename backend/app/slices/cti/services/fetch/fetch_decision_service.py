"""Dispatch / park / reject decision logic for Stage-1 candidates."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from app.slices.cti.dto.fetch_dto import FetchDecisionResult, RawArtifactCandidate
from app.slices.cti.enums import ContentKind, FetchDecision, FetchStatus, RejectionReason
from app.slices.cti.services.shared.deduplication_service import DedupDecision

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)

_PAYWALL_DOMAINS = frozenset({
    "nytimes.com",
    "wsj.com",
    "ft.com",
    "washingtonpost.com",
    "bloomberg.com",
    "reuters.com",
    "economist.com",
    "thetimes.co.uk",
    "telegraph.co.uk",
    "hbr.org",
})

_PAYWALL_PREVIEW_MAX_WORDS = 50


def _extract_root_domain(url: str | None) -> str:
    """Return root domain (e.g. 'nytimes.com') from a URL."""
    if not url:
        return ""
    try:
        host = urlparse(url).hostname or ""
        parts = host.lower().split(".")
        return ".".join(parts[-2:]) if len(parts) >= 2 else host
    except Exception:  # noqa: BLE001
        return ""


def _word_count(text: str | None) -> int:
    return len(_WORD_RE.findall(text or ""))


class FetchDecisionService:
    """Single point of truth for Stage-1 dispatch decisions."""

    def decide(
        self,
        *,
        candidate: RawArtifactCandidate,
        dedup: DedupDecision,
        content_kind: ContentKind | None,
    ) -> FetchDecisionResult:
        # 1. Already rejected by fetcher (anti-bot, timeout, etc.)
        if candidate.fetch_status == FetchStatus.REJECTED:
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason=f"fetcher_rejected:{candidate.rejection_reason}",
                rejection_reason=candidate.rejection_reason,
            )

        # 2. Empty payload
        payload_present = bool(candidate.raw_content or candidate.summary or candidate.raw_payload)
        if not payload_present:
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason="no_payload",
                rejection_reason=RejectionReason.EMPTY_PAYLOAD,
            )

        # 3. Dedup — source-item or canonical URL
        if dedup.is_duplicate:
            reason_enum = (
                RejectionReason.DUPLICATE_SOURCE_ITEM
                if dedup.reason == "duplicate_source_item"
                else RejectionReason.DUPLICATE_CANONICAL_URL
            )
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason=f"dedup:{dedup.reason}",
                rejection_reason=reason_enum,
            )

        # 4. API payloads are parked (not dispatched to Stage 2)
        if content_kind == ContentKind.STRUCTURED_API_PAYLOAD:
            return FetchDecisionResult(
                decision=FetchDecision.PARK,
                reason="api_payload_parked",
            )

        # 5. Paywalled content without usable summary
        if content_kind == ContentKind.PAYWALLED_CONTENT:
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason="paywalled_no_summary",
                rejection_reason=RejectionReason.PAYWALL_DETECTED,
            )

        # 5b. Paywall-preview detector: short RSS fallback from known paywall domains
        if content_kind == ContentKind.RSS_SUMMARY_ONLY:
            wc = _word_count(candidate.summary or candidate.raw_content)
            domain = _extract_root_domain(candidate.canonical_url or candidate.raw_url)
            if wc < _PAYWALL_PREVIEW_MAX_WORDS and domain in _PAYWALL_DOMAINS:
                return FetchDecisionResult(
                    decision=FetchDecision.REJECT,
                    reason=f"paywall_preview:{domain}:words={wc}",
                    rejection_reason=RejectionReason.PAYWALL_DETECTED,
                )

        # 6. Poor / unsupported content
        if content_kind in {ContentKind.POOR_CONTENT, ContentKind.UNSUPPORTED_CONTENT}:
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason="poor_or_unsupported_content",
                rejection_reason=RejectionReason.UNSUPPORTED_CONTENT_KIND,
            )

        # 7. Need canonical URL for article dispatch
        if not candidate.canonical_url:
            return FetchDecisionResult(
                decision=FetchDecision.REJECT,
                reason="no_canonical_url_for_article",
                rejection_reason=RejectionReason.NO_CANONICAL_URL,
            )

        # 8. Everything else → process
        return FetchDecisionResult(
            decision=FetchDecision.PROCESS,
            reason="eligible_for_stage2",
        )
