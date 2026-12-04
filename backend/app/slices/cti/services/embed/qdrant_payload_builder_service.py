"""Comprehensive Qdrant payload builder for CTI article vectors.

Builds a rich, deterministic, filter-friendly payload from article
metadata, classification tags, CVE enrichment, ATT&CK mappings,
threat entities, and IOC summaries.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.slices.cti.models import CtiArticle


class QdrantPayloadBuilderService:
    """Builds a Qdrant point payload for a single CTI article."""

    def build(
        self,
        *,
        article: CtiArticle,
        source_name: str,
        source_type: str | None = None,
        enrichment_status: str,
        tags: list[dict],
        iocs: list[dict],
        entities: list[dict],
        attack_techniques: list[dict],
        cves: list[dict],
        embedding_model: str,
        embedding_text_version: str,
    ) -> dict:
        normalized_tags = self._normalize_labels(tags)
        tag_families = self._group_tag_families(tags)
        category = self._derive_category(tags, normalized_tags)

        # ATT&CK
        attack_ids, attack_names = self._extract_attack_fields(attack_techniques)

        # CVE aggregates
        cve_ids = self._extract_cve_ids(cves)
        max_cvss, max_severity = self._extract_max_cvss(cves)
        has_kev = any(cve.get("in_kev") for cve in cves if isinstance(cve, dict))
        has_epss = any(cve.get("epss_score") is not None for cve in cves if isinstance(cve, dict))

        # IOC
        ioc_types = self._extract_ioc_types(iocs)

        # Entities by type
        threat_actors = self._extract_entity_values(entities, "threat_actor")
        malware_names = self._extract_entity_values(entities, "malware")
        tools = self._extract_entity_values(entities, "tool")

        return {
            # Identity
            "article_id": str(article.id),
            "title": article.title,
            "canonical_url": article.canonical_url,
            # Source
            "source": source_name,
            "source_type": source_type,
            # Temporal
            "published_at": article.published_at.isoformat() if article.published_at else None,
            "indexed_at": datetime.now(UTC).isoformat(),
            # Quality / status
            "language": article.language,
            "word_count": article.word_count,
            "quality_score": article.quality_composite_score,
            "article_status": "embedded",
            "enrichment_status": enrichment_status,
            # Classification
            "category": category,
            "tags": normalized_tags,
            "tag_families": tag_families,
            # ATT&CK
            "attack_technique_ids": attack_ids,
            "attack_technique_names": attack_names,
            # CVE
            "cve_ids": cve_ids,
            "cve_count": len(cve_ids),
            "max_cvss_score": max_cvss,
            "max_cvss_severity": max_severity,
            "has_kev_cve": has_kev,
            "has_epss_cve": has_epss,
            # IOC
            "ioc_types": ioc_types,
            "ioc_count": len(iocs) if iocs else 0,
            # Entities
            "threat_actors": threat_actors,
            "malware_names": malware_names,
            "tools": tools,
            # Provenance
            "embedding_model": embedding_model,
            "embedding_text_version": embedding_text_version,
        }

    # ------------------------------------------------------------------
    # Tag helpers
    # ------------------------------------------------------------------

    def _normalize_labels(self, tags: list[dict]) -> list[str]:
        values: set[str] = set()
        for tag in tags or []:
            label = str((tag or {}).get("label", "")).strip()
            if label:
                values.add(label)
        return sorted(values)

    def _group_tag_families(self, tags: list[dict]) -> dict[str, list[str]]:
        families: dict[str, set[str]] = {}
        for tag in tags or []:
            if not isinstance(tag, dict):
                continue
            family = str(tag.get("taxonomy_family", "") or tag.get("classification_model", "")).strip()
            label = str(tag.get("label", "")).strip()
            if family and label:
                families.setdefault(family, set()).add(label)
        return {k: sorted(v) for k, v in sorted(families.items())}

    def _derive_category(self, tags: list[dict], normalized_tags: list[str]) -> str:
        best_label = None
        best_score = float("-inf")
        for tag in tags or []:
            if not isinstance(tag, dict):
                continue
            label = str(tag.get("label", "")).strip()
            try:
                score = float(tag.get("score", 0.0))
            except (TypeError, ValueError):
                score = 0.0
            if label and score > best_score:
                best_label = label
                best_score = score
        if best_label:
            return best_label
        if normalized_tags:
            return normalized_tags[0]
        return "Other"

    # ------------------------------------------------------------------
    # ATT&CK helpers
    # ------------------------------------------------------------------

    def _extract_attack_fields(self, techniques: list[dict]) -> tuple[list[str], list[str]]:
        ids: list[str] = []
        names: list[str] = []
        seen: set[str] = set()
        for tech in techniques or []:
            if not isinstance(tech, dict):
                continue
            tid = str(tech.get("technique_id", "")).strip()
            if not tid or tid in seen:
                continue
            seen.add(tid)
            ids.append(tid)
            name = str(tech.get("technique_name", "")).strip()
            if name:
                names.append(name)
        return sorted(ids), sorted(names)

    # ------------------------------------------------------------------
    # CVE helpers
    # ------------------------------------------------------------------

    def _extract_cve_ids(self, cves: list[dict]) -> list[str]:
        ids: set[str] = set()
        for cve in cves or []:
            if not isinstance(cve, dict):
                continue
            cve_id = str(cve.get("cve_id", "")).strip()
            if cve_id:
                ids.add(cve_id)
        return sorted(ids)

    def _extract_max_cvss(self, cves: list[dict]) -> tuple[float | None, str | None]:
        max_score: float | None = None
        max_severity: str | None = None
        for cve in cves or []:
            if not isinstance(cve, dict):
                continue
            try:
                score = float(cve.get("cvss_base_score", 0) or 0)
            except (TypeError, ValueError):
                continue
            if max_score is None or score > max_score:
                max_score = score
                max_severity = str(cve.get("cvss_severity", "")).strip() or None
        return max_score, max_severity

    # ------------------------------------------------------------------
    # IOC / Entity helpers
    # ------------------------------------------------------------------

    def _extract_ioc_types(self, iocs: list[dict]) -> list[str]:
        values: set[str] = set()
        for ioc in iocs or []:
            if not isinstance(ioc, dict):
                continue
            ioc_type = str(ioc.get("ioc_type", "")).strip()
            if ioc_type:
                values.add(ioc_type)
        return sorted(values)

    def _extract_entity_values(self, entities: list[dict], entity_type: str) -> list[str]:
        values: set[str] = set()
        for ent in entities or []:
            if not isinstance(ent, dict):
                continue
            if str(ent.get("entity_type", "")).strip() == entity_type:
                value = str(ent.get("value", "")).strip()
                if value:
                    values.add(value)
        return sorted(values)
