"""Local context slicing for per-zone extraction prompts."""

from __future__ import annotations

from app.slices.architecture.services.extraction_constants import (
    INFRA_CUE_TERMS,
    MAX_ZONE_CONTEXT_CHARS,
    MAX_ZONE_CONTEXT_WORDS,
)
from app.slices.architecture.services.extraction_models import CandidateZone
from app.slices.architecture.services.text_utils import normalize_for_match, tokenize


MANAGEMENT_ZONE_HINT_TOKENS = {
    "management",
    "identity",
    "security",
    "admin",
    "governance",
    "control",
}

MANAGEMENT_ZONE_CONTEXT_TOKENS = {
    "iam",
    "identity",
    "idp",
    "sso",
    "oauth",
    "oidc",
    "secrets",
    "secret",
    "vault",
    "key",
    "kms",
    "certificate",
    "rbac",
    "privilege",
}


def slice_zone_local_context(raw_text: str, zone: CandidateZone) -> tuple[str, list[str]]:
    warnings: list[str] = []
    chunks = split_extraction_chunks(raw_text)
    if not chunks:
        warnings.append(f"Zone context slicing found no text chunks for '{zone.name}'")
        return "", warnings

    zone_name_normalized = normalize_for_match(zone.name)
    zone_tokens = set(tokenize(f"{zone.name} {zone.zone_key} {zone.zone_type} {' '.join(zone.evidence)}"))
    if zone_tokens.intersection(MANAGEMENT_ZONE_HINT_TOKENS):
        zone_tokens.update(MANAGEMENT_ZONE_CONTEXT_TOKENS)
    scored: list[tuple[int, int]] = []

    for index, chunk in enumerate(chunks):
        chunk_norm = normalize_for_match(chunk)
        score = 0
        if zone_name_normalized and zone_name_normalized in chunk_norm:
            score += 8

        token_hits = sum(1 for token in zone_tokens if token in chunk_norm)
        score += min(token_hits, 8) * 2

        evidence_hits = sum(
            1 for item in zone.evidence if normalize_for_match(item) and normalize_for_match(item) in chunk_norm
        )
        score += evidence_hits * 2

        cue_hits = sum(1 for cue in INFRA_CUE_TERMS if cue in chunk_norm)
        score += cue_hits

        if score >= 3:
            scored.append((score, index))

    selected_indices: set[int] = set()
    if scored:
        top_scored = sorted(scored, key=lambda item: (-item[0], item[1]))[:6]
        for _, chunk_index in top_scored:
            selected_indices.add(chunk_index)
            if chunk_index - 1 >= 0:
                selected_indices.add(chunk_index - 1)
            if chunk_index + 1 < len(chunks):
                selected_indices.add(chunk_index + 1)
    else:
        overlap_scores: list[tuple[int, int]] = []
        for index, chunk in enumerate(chunks):
            chunk_tokens = set(tokenize(chunk))
            overlap = len(zone_tokens.intersection(chunk_tokens))
            if overlap > 0:
                overlap_scores.append((overlap, index))
        for _, chunk_index in sorted(overlap_scores, key=lambda item: (-item[0], item[1]))[:3]:
            selected_indices.add(chunk_index)
        if not selected_indices:
            warnings.append(f"Zone context fallback produced empty local context for '{zone.name}'")

    ordered = [chunks[index] for index in sorted(selected_indices)]
    local_context = "\n\n".join(ordered).strip()
    local_context = cap_text(local_context, max_words=MAX_ZONE_CONTEXT_WORDS, max_chars=MAX_ZONE_CONTEXT_CHARS)
    return local_context, warnings


def split_extraction_chunks(raw_text: str, *, target_words: int = 140) -> list[str]:
    words = raw_text.split()
    if not words:
        return []
    chunks: list[str] = []
    for start in range(0, len(words), target_words):
        segment = words[start : start + target_words]
        if segment:
            chunks.append(" ".join(segment))
    return chunks


def cap_text(text: str, *, max_words: int, max_chars: int) -> str:
    words = text.split()
    if len(words) > max_words:
        words = words[:max_words]
    capped = " ".join(words)
    if len(capped) > max_chars:
        capped = capped[:max_chars]
    return capped

