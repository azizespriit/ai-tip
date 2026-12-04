"""RSS/Atom acquisition service for Stage-1."""

from __future__ import annotations

import calendar
import re
from datetime import UTC, datetime

import structlog

from app.slices.cti.clients import RssClient
from app.slices.cti.dto.fetch_dto import RawArtifactCandidate
from app.slices.cti.enums import ContentKind, FetchStatus, RejectionReason
from app.slices.cti.models import CtiSource
from app.slices.cti.services.fetch.article_page_fetch_service import ArticlePageFetchService
from app.slices.cti.services.fetch.fetch_fingerprint_service import FetchFingerprintService

logger = structlog.get_logger(__name__)

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)
_SUMMARY_FALLBACK_MIN_WORDS = 15
_PAGE_FETCH_THRESHOLD_WORDS = 9999

_FALLBACK_ELIGIBLE_REASONS: frozenset[RejectionReason | None] = frozenset({
    RejectionReason.ANTI_BOT_OR_LOGIN_PAGE,
    RejectionReason.BOT_BLOCK_DETECTED,
    RejectionReason.EMPTY_PAYLOAD,
    RejectionReason.UNSUPPORTED_CONTENT_KIND,
    RejectionReason.RATE_LIMITED,
    RejectionReason.TIMEOUT,
})


def _to_datetime(value) -> datetime | None:
    if value is None:
        return None
    try:
        timestamp = calendar.timegm(value)
        return datetime.fromtimestamp(timestamp, tz=UTC)
    except Exception:  # noqa: BLE001
        return None


def _count_words(text: str | None) -> int:
    return len(_WORD_RE.findall(text or ""))


class FeedFetchService:
    def __init__(
        self,
        rss_client: RssClient,
        page_fetch_service: ArticlePageFetchService,
        fingerprint_service: FetchFingerprintService,
    ) -> None:
        self.rss_client = rss_client
        self.page_fetch_service = page_fetch_service
        self.fingerprint_service = fingerprint_service

    def fetch_source(self, source: CtiSource) -> list[RawArtifactCandidate]:
        parsed = self.rss_client.fetch(source.url)
        entries = getattr(parsed, "entries", []) or []
        candidates: list[RawArtifactCandidate] = []

        for entry in entries:
            title = getattr(entry, "title", None)
            link = getattr(entry, "link", None)
            summary = getattr(entry, "summary", None) or getattr(entry, "description", None)
            entry_id = getattr(entry, "id", None)
            published_at = _to_datetime(getattr(entry, "published_parsed", None))

            source_item_id = self.fingerprint_service.compute_source_item_id(
                entry_id=entry_id, link=link, title=title,
            )

            candidate = RawArtifactCandidate(
                source_item_id=source_item_id,
                raw_url=link,
                canonical_url=link,
                title=title,
                summary=summary,
                raw_content=summary,
                raw_payload=None,
                content_type=ContentKind.RSS_SUMMARY_ONLY,
                http_status=200,
                content_kind=ContentKind.RSS_SUMMARY_ONLY,
                dispatch_to_stage2=True,
                published_at=published_at,
            )

            # Always attempt full-page fetch for RSS articles with a link
            if bool(link):
                self._try_full_page_fetch(candidate, link)

            # Compute raw fingerprint on whatever content we ended up with
            candidate.raw_fingerprint = self.fingerprint_service.compute_raw_fingerprint(
                candidate.raw_content,
            )

            candidates.append(candidate)

        return candidates

    def _try_full_page_fetch(self, candidate: RawArtifactCandidate, url: str) -> None:
        page = self.page_fetch_service.fetch_page(url)

        if page.success:
            candidate.raw_url = page.raw_url or url
            candidate.raw_content = page.raw_content
            candidate.content_type = page.content_type or "text/html"
            candidate.http_status = page.http_status or 200
            candidate.content_kind = ContentKind.HTML_ARTICLE
            return

        # Fallback to RSS summary when page fetch fails for transient/blocking reasons
        summary_words = _count_words(candidate.summary)
        if summary_words >= _SUMMARY_FALLBACK_MIN_WORDS and page.rejection_reason in _FALLBACK_ELIGIBLE_REASONS:
            candidate.raw_content = candidate.summary
            candidate.content_type = ContentKind.RSS_SUMMARY_ONLY
            candidate.content_kind = ContentKind.RSS_SUMMARY_ONLY
            candidate.http_status = page.http_status
            candidate.error_message = (
                f"page_fetch_failed reason={page.rejection_reason} "
                f"detector={page.detector} summary_fallback=true"
            )
            return

        # Hard rejection
        candidate.fetch_status = FetchStatus.REJECTED
        candidate.rejection_reason = page.rejection_reason or RejectionReason.UNSUPPORTED_CONTENT_KIND
        candidate.http_status = page.http_status
        candidate.dispatch_to_stage2 = False
        candidate.error_message = (
            f"page_fetch_failed reason={page.rejection_reason} "
            f"detector={page.detector} status={page.http_status}"
        )
