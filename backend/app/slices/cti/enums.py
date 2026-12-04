"""Typed enums for CTI pipeline stages 1–5."""

from __future__ import annotations

from enum import StrEnum


# ---------------------------------------------------------------------------
# Stage 1 — Fetch
# ---------------------------------------------------------------------------

class FetchStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    REJECTED = "rejected"
    SKIPPED = "skipped"


class RejectionReason(StrEnum):
    DUPLICATE_CANONICAL_URL = "duplicate_canonical_url"
    DUPLICATE_SOURCE_ITEM = "duplicate_source_item"
    DUPLICATE_RAW_FINGERPRINT = "duplicate_raw_fingerprint"
    EMPTY_PAYLOAD = "empty_payload"
    UNSUPPORTED_CONTENT_KIND = "unsupported_content_kind"
    ANTI_BOT_OR_LOGIN_PAGE = "anti_bot_or_login_page"
    PAYWALL_DETECTED = "paywall_detected"
    BOT_BLOCK_DETECTED = "bot_block_detected"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    ITEM_LOCK_HELD = "item_lock_held"
    NO_CANONICAL_URL = "no_canonical_url"


class FetchDecision(StrEnum):
    """Dispatch decision for a fetched candidate."""
    PROCESS = "process"
    PARK = "park"
    REJECT = "reject"


class ContentKind(StrEnum):
    """Content type classification for fetched artifacts."""
    HTML_ARTICLE = "html_article"
    RSS_SUMMARY_ONLY = "rss_summary_only"
    STRUCTURED_API_PAYLOAD = "structured_api_payload"
    PAYWALLED_CONTENT = "paywalled_content"
    POOR_CONTENT = "invalid_or_poor_content"
    UNSUPPORTED_CONTENT = "unsupported_content"


class JobEventKind(StrEnum):
    """Events recorded on the IngestionJobEvent trail."""
    ITEM_FETCHED = "item_fetched"
    ITEM_REJECTED = "item_rejected"
    ITEM_SKIPPED = "item_skipped"
    ITEM_DISPATCHED = "item_dispatched"
    ITEM_PARKED = "item_parked"
    ITEM_CLEANED = "item_cleaned"
    ITEM_DEDUPED = "item_deduped"
    ITEM_EXTRACTED = "item_extracted"
    ITEM_EXTRACT_SKIPPED = "item_extract_skipped"
    ITEM_ENRICHED = "item_enriched"
    ITEM_ENRICH_SKIPPED = "item_enrich_skipped"
    ITEM_CVE_ENRICHED = "item_cve_enriched"
    ITEM_CVE_ENRICH_FAILED = "item_cve_enrich_failed"
    ITEM_EMBEDDED = "item_embedded"
    ITEM_EMBED_SKIPPED = "item_embed_skipped"
    ITEM_EMBED_FAILED = "item_embed_failed"
    STAGE_ERROR = "stage_error"


# ---------------------------------------------------------------------------
# Stage 2 — Clean
# ---------------------------------------------------------------------------

class ExtractionMethod(StrEnum):
    TRAFILATURA = "trafilatura"
    READABILITY_LXML = "readability-lxml"
    DOM_HEURISTIC = "dom-heuristic"
    RSS_PASSTHROUGH = "rss_passthrough"


class UsabilityDecision(StrEnum):
    USABLE = "usable"
    DEGRADED = "degraded"
    REJECTED = "rejected"


class DegradationReason(StrEnum):
    LOW_WORD_COUNT = "low_word_count"
    TRUNCATED = "truncated"
    HIGH_BOILERPLATE = "high_boilerplate"
    LOW_CTI_DENSITY = "low_cti_density"
    LANGUAGE_LOW_CONFIDENCE = "language_low_confidence"
    RSS_SUMMARY_FALLBACK = "rss_summary_fallback"
    LOW_PARAGRAPH_COUNT = "low_paragraph_count"
    LOW_COMPOSITE_SCORE = "low_composite_score"


class CleanRejectionReason(StrEnum):
    DUPLICATE_CONTENT_HASH = "dedup:duplicate_content_hash"
    DUPLICATE_CANONICAL_URL = "dedup:duplicate_canonical_url"
    UNSUPPORTED_CONTENT_KIND = "kind_detect:unsupported_content_kind"
    EMPTY_AFTER_EXTRACTION = "extract_primary:empty_after_clean"
    LANGUAGE_REJECTED = "lang_gate:non_english"
    QUALITY_GATE_FAILED = "quality_gate:rejected"


# ---------------------------------------------------------------------------
# Stage 3 — Extract
# ---------------------------------------------------------------------------

class IocType(StrEnum):
    """IOC type classifications recognised by the extraction pipeline."""
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    DOMAIN = "domain"
    URL = "url"
    MD5 = "md5"
    SHA1 = "sha1"
    SHA256 = "sha256"
    CVE = "cve"
    EMAIL = "email"
    FILENAME = "filename"


class EntityType(StrEnum):
    """Threat entity types produced by NER extraction."""
    THREAT_ACTOR = "threat_actor"
    MALWARE = "malware"
    TOOL = "tool"
    VULNERABILITY = "vulnerability"
    CAMPAIGN = "campaign"
    INTRUSION_SET = "intrusion_set"
    IDENTITY = "identity"
    INFRASTRUCTURE = "infrastructure"


class EntityStatus(StrEnum):
    """Confidence-gated acceptance status for extracted entities."""
    ACCEPTED = "accepted"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"


class ClassificationFamily(StrEnum):
    """Taxonomy families for zero-shot article classification."""
    ATTACK_TYPE = "attack_type"
    ARTICLE_TYPE = "article_type"
    TARGET_SECTOR = "target_sector"


class AttackMappingMethod(StrEnum):
    """How an ATT&CK technique was mapped to an article."""
    SMET_SEMANTIC = "smet_semantic"
    KEYWORD_EVIDENCE = "keyword_evidence"
    KEYWORD_FALLBACK = "keyword_fallback"
    MANUAL = "manual"


class Stage3Decision(StrEnum):
    """Outcome of Stage-3 extraction for an article."""
    EXTRACTED = "extracted"
    SKIPPED_TERMINAL = "skipped_terminal"
    SKIPPED_NOT_USABLE = "skipped_not_usable"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Stage 4 — Enrich
# ---------------------------------------------------------------------------

class Stage4Decision(StrEnum):
    """Outcome of Stage-4 enrichment for an article."""
    ENRICHED = "enriched"
    ENRICHED_PARTIAL = "enriched_partial"
    SKIPPED_TERMINAL = "skipped_terminal"
    SKIPPED_NO_CVES = "skipped_no_cves"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Stage 5 — Embed / Index
# ---------------------------------------------------------------------------

class Stage5Decision(StrEnum):
    """Outcome of Stage-5 embedding / indexing for an article."""
    EMBEDDED = "embedded"
    SKIPPED_ALREADY_INDEXED = "skipped_already_indexed"
    SKIPPED_NOT_ELIGIBLE = "skipped_not_eligible"
    REINDEX = "reindex"
    FAILED_TERMINAL = "failed_terminal"
    FAILED_RETRYABLE = "failed_retryable"


# ---------------------------------------------------------------------------
# Shared
# ---------------------------------------------------------------------------

class ArticleStatus(StrEnum):
    RAW = "raw"
    CLEANED = "cleaned"
    EXTRACTED = "extracted"
    ENRICHED = "enriched"
    EMBEDDED = "embedded"
    FAILED = "failed"
    REJECTED = "rejected"


class IngestionJobType(StrEnum):
    FETCH = "fetch"
    CLEAN = "clean"
    EXTRACT = "extract"
    ENRICH = "enrich"
    EMBED = "embed"
    FULL_PIPELINE = "full_pipeline"


class IngestionJobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
