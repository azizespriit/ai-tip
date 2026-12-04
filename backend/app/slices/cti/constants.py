"""Constants for CTI Stage-1 ingestion."""

from __future__ import annotations

FETCH_STATUS_SUCCESS = "success"
FETCH_STATUS_FAILED = "failed"
FETCH_STATUS_REJECTED = "rejected"
FETCH_STATUS_SKIPPED = "skipped"

REJECTION_DUPLICATE_CANONICAL = "duplicate_canonical_url"
REJECTION_DUPLICATE_SOURCE_ITEM = "duplicate_source_item"
REJECTION_EMPTY_PAYLOAD = "empty_payload"
REJECTION_UNSUPPORTED_CONTENT_KIND = "unsupported_content_kind"
REJECTION_ANTI_BOT = "anti_bot_or_login_page"

CONTENT_KIND_HTML = "text/html"
CONTENT_KIND_JSON = "application/json"
CONTENT_KIND_RSS_SUMMARY = "rss_summary"

LOCK_KEY_SOURCE = "cti:lock:source:{source_id}"
LOCK_KEY_ITEM = "cti:lock:item:{source_id}:{item_key}"
CIRCUIT_KEY_OPEN_UNTIL = "cti:circuit:open_until:{source_id}"
CIRCUIT_KEY_FAILURES = "cti:circuit:failures:{source_id}"
