"""Deterministic Stage-5 Qdrant payload builder."""

from __future__ import annotations

from app.slices.cti.models import CtiArticle


class QdrantPayloadService:
    def build(
        self,
        *,
        article: CtiArticle,
        source_name: str,
        tags: list[dict],
        iocs: list[dict],
    ) -> dict:
        normalized_tags = self._normalize_tags(tags)
        category = self._derive_category(tags, normalized_tags)
        ioc_types = self._normalize_ioc_types(iocs)

        return {
            "article_id": str(article.id),
            "title": article.title,
            "source": source_name,
            "source_name": source_name,
            "published_at": article.published_at.isoformat() if article.published_at else None,
            "category": category,
            "tags": normalized_tags,
            "ioc_types": ioc_types,
            "status": "embedded",
        }

    def _normalize_tags(self, tags: list[dict]) -> list[str]:
        values: set[str] = set()
        for tag in tags or []:
            label = str((tag or {}).get("label", "")).strip()
            if label:
                values.add(label)
        return sorted(values)

    def _derive_category(self, tags: list[dict], normalized_tags: list[str]) -> str:
        best_label = None
        best_score = float("-inf")
        for tag in tags or []:
            label = str((tag or {}).get("label", "")).strip()
            try:
                score = float((tag or {}).get("score", 0.0))
            except Exception:  # noqa: BLE001
                score = 0.0
            if label and score > best_score:
                best_label = label
                best_score = score
        if best_label:
            return best_label
        if normalized_tags:
            return normalized_tags[0]
        return "Other"

    def _normalize_ioc_types(self, iocs: list[dict]) -> list[str]:
        values: set[str] = set()
        for ioc in iocs or []:
            ioc_type = str((ioc or {}).get("ioc_type", "")).strip()
            if ioc_type:
                values.add(ioc_type)
        return sorted(values)
