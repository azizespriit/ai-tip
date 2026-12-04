"""Deterministic CTI-signal-rich embedding text construction for Stage-5.

Composes a structured text from article metadata, classification tags,
CVE data, ATT&CK mappings, threat entities, and the editorial body.
Produces a SHA-256 hash for change detection and idempotent reindex.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from app.core.config import settings
from app.slices.cti.dto.embed_dto import EmbeddingTextResult
from app.slices.cti.services.embed.embedding_retry_service import TerminalEmbeddingError

_INLINE_SPACE_RE = re.compile(r"[ \t]+")
_BLANK_RE = re.compile(r"\n{3,}")


class EmbeddingTextBuilderService:
    """Builds a deterministic, section-based text for the embedding model.

    The resulting text is structured so the embedding captures both the
    editorial content and the key CTI signals (tags, CVEs, techniques,
    entities) that improve semantic retrieval quality.
    """

    def __init__(
        self,
        *,
        max_chars: int | None = None,
        text_version: str | None = None,
    ) -> None:
        self._max_chars = max_chars or settings.cti_stage5_embedding_max_chars
        self._text_version = text_version or settings.cti_stage5_embedding_text_version

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build(
        self,
        *,
        title: str | None,
        summary: str | None,
        cleaned_content: str | None,
        analysis_text: str | None,
        tags: list[dict] | None = None,
        cves: list[dict] | None = None,
        attack_techniques: list[dict] | None = None,
        entities: list[dict] | None = None,
    ) -> EmbeddingTextResult:
        if not cleaned_content or not cleaned_content.strip():
            raise TerminalEmbeddingError("stage5:cleaned_content_missing")

        sections: list[tuple[str, str]] = []

        # --- Title ---
        title_text = self._normalize_line(title)
        if title_text:
            sections.append(("title", f"Title: {title_text}"))

        # --- Summary ---
        summary_text = self._normalize_line(summary)
        if summary_text:
            sections.append(("summary", f"Summary: {summary_text[:500]}"))

        # --- Classification tags ---
        tag_line = self._build_tag_line(tags)
        if tag_line:
            sections.append(("tags", f"Tags: {tag_line}"))

        # --- CVEs ---
        cve_line = self._build_cve_line(cves)
        if cve_line:
            sections.append(("cves", f"CVEs: {cve_line}"))

        # --- ATT&CK techniques ---
        attack_line = self._build_attack_line(attack_techniques)
        if attack_line:
            sections.append(("attack", f"ATT&CK: {attack_line}"))

        # --- Threat entities ---
        entity_line = self._build_entity_line(entities)
        if entity_line:
            sections.append(("entities", f"Threat Entities: {entity_line}"))

        # --- Editorial body (largest section, truncated last) ---
        body = self._normalize_body(analysis_text or cleaned_content)

        # Assemble header, then truncate body to fit max_chars
        header = "\n".join(text for _, text in sections)
        separator = "\n---\n" if header else ""
        budget = self._max_chars - len(header) - len(separator)
        if budget < 200:
            # Header alone is too large; trim header and keep more body
            budget = 200
        body = body[:budget]
        sections.append(("body", body))

        composed = f"{header}{separator}{body}" if header else body
        text_hash = hashlib.sha256(composed.encode("utf-8")).hexdigest()

        return EmbeddingTextResult(
            text=composed,
            text_hash=text_hash,
            text_version=self._text_version,
            char_count=len(composed),
            sections_included=[name for name, _ in sections],
        )

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------

    def _build_tag_line(self, tags: list[dict] | None) -> str:
        if not tags:
            return ""
        labels: set[str] = set()
        for tag in tags:
            label = str((tag or {}).get("label", "")).strip()
            if label:
                labels.add(label)
        return ", ".join(sorted(labels)) if labels else ""

    def _build_cve_line(self, cves: list[dict] | None) -> str:
        if not cves:
            return ""
        parts: list[str] = []
        for cve in cves:
            if not isinstance(cve, dict):
                continue
            cve_id = str(cve.get("cve_id", "")).strip()
            if not cve_id:
                continue
            severity = cve.get("cvss_severity") or ""
            part = f"{cve_id} ({severity})" if severity else cve_id
            parts.append(part)
        return ", ".join(sorted(parts)) if parts else ""

    def _build_attack_line(self, techniques: list[dict] | None) -> str:
        if not techniques:
            return ""
        parts: list[str] = []
        seen: set[str] = set()
        for tech in techniques:
            if not isinstance(tech, dict):
                continue
            tid = str(tech.get("technique_id", "")).strip()
            if not tid or tid in seen:
                continue
            seen.add(tid)
            name = str(tech.get("technique_name", "")).strip()
            parts.append(f"{tid} {name}" if name else tid)
        return ", ".join(sorted(parts)) if parts else ""

    def _build_entity_line(self, entities: list[dict] | None) -> str:
        if not entities:
            return ""
        by_type: dict[str, set[str]] = {}
        for ent in entities:
            if not isinstance(ent, dict):
                continue
            etype = str(ent.get("entity_type", "")).strip()
            value = str(ent.get("value", "")).strip()
            if etype and value:
                by_type.setdefault(etype, set()).add(value)
        if not by_type:
            return ""
        parts = []
        for etype in sorted(by_type):
            values = ", ".join(sorted(by_type[etype]))
            parts.append(f"[{etype}] {values}")
        return "; ".join(parts)

    # ------------------------------------------------------------------
    # Text normalization helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_line(text: str | None) -> str:
        if not text:
            return ""
        return _INLINE_SPACE_RE.sub(" ", text.replace("\n", " ")).strip()

    @staticmethod
    def _normalize_body(text: str) -> str:
        normalized_lines = []
        for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            line = _INLINE_SPACE_RE.sub(" ", raw_line).strip()
            if line:
                normalized_lines.append(line)
        prepared = "\n\n".join(normalized_lines)
        return _BLANK_RE.sub("\n\n", prepared).strip()
