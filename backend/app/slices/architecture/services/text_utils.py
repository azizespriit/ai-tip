"""Shared text normalization and evidence utilities."""

from __future__ import annotations

import re


def normalize_for_match(text: str) -> str:
    collapsed = re.sub(r"\s+", " ", text.lower())
    return re.sub(r"[^a-z0-9\s:/._-]", " ", collapsed).strip()


def tokenize(text: str) -> list[str]:
    return [token for token in normalize_for_match(text).split() if len(token) >= 3]


def none_if_empty(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_string_list(values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    normalized = [str(value).strip() for value in values if str(value).strip()]
    return sorted(set(normalized))


def slugify(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return normalized or "item"


def normalize_evidence_items(value: object) -> list[str]:
    if isinstance(value, str):
        cleaned = value.strip()
        return [cleaned] if cleaned else []
    if not isinstance(value, list):
        return []
    normalized: list[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            normalized.append(text[:4000])
    return list(dict.fromkeys(normalized))


def flatten_evidence(value: object) -> str:
    if isinstance(value, list):
        evidence_items = normalize_evidence_items(value)
        if not evidence_items:
            return ""
        return evidence_items[0]
    if value is None:
        return ""
    return str(value).strip()


def is_evidence_supported(evidence: str, normalized_source: str) -> bool:
    normalized_evidence = normalize_for_match(evidence)
    if not normalized_evidence:
        return False
    if normalized_evidence in normalized_source:
        return True

    tokens = set(tokenize(normalized_evidence))
    if not tokens:
        return False
    hit_count = sum(1 for token in tokens if token in normalized_source)
    required = max(1, min(3, len(tokens) // 2))
    return hit_count >= required


def summarize_warnings(warnings: list[str]) -> str | None:
    if not warnings:
        return None
    unique = list(dict.fromkeys(warnings))
    return " | ".join(unique[:5])

