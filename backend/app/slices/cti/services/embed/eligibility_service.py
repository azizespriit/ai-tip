"""Stage-5 indexing eligibility and reindex decision logic.

Determines whether an article should be embedded, skipped, or
reindexed based on its status, content hash, text version, and
force-reembed flag.
"""

from __future__ import annotations

from app.slices.cti.enums import Stage5Decision
from app.slices.cti.models import CtiArticle


ELIGIBLE_STATUSES: frozenset[str] = frozenset({"enriched", "embedded"})


class Stage5EligibilityService:
    """Evaluates whether an article needs (re-)indexing."""

    def __init__(
        self,
        *,
        text_version: str,
    ) -> None:
        self._text_version = text_version

    def evaluate(
        self,
        *,
        article: CtiArticle,
        embedding_text_hash: str,
        enrichment_status: str,
        force_reembed: bool = False,
    ) -> Stage5Decision:
        # Gate: article must be in an eligible pipeline status
        if article.status not in ELIGIBLE_STATUSES:
            return Stage5Decision.SKIPPED_NOT_ELIGIBLE

        # Gate: must have content
        if not article.cleaned_content or not article.cleaned_content.strip():
            return Stage5Decision.FAILED_TERMINAL

        # Gate: enrichment status must be valid
        if enrichment_status not in {"full", "partial"}:
            return Stage5Decision.FAILED_TERMINAL

        # Force flag overrides skip logic
        if force_reembed:
            return Stage5Decision.EMBEDDED

        # Already-embedded articles: check for staleness
        if article.status == "embedded":
            stored_hash = getattr(article, "embedding_text_hash", None)
            stored_version = getattr(article, "embedding_text_version", None)

            if (
                stored_hash is not None
                and stored_hash == embedding_text_hash
                and stored_version == self._text_version
            ):
                return Stage5Decision.SKIPPED_ALREADY_INDEXED

            # Content or version changed — reindex
            return Stage5Decision.REINDEX

        # Default: proceed with embedding
        return Stage5Decision.EMBEDDED
