"""Taxonomy label families for zero-shot classification."""

from __future__ import annotations

from app.slices.cti.enums import ClassificationFamily


class ClassificationTaxonomyService:
    """Provides candidate labels grouped by taxonomy family."""

    _FAMILIES: dict[ClassificationFamily, list[str]] = {
        ClassificationFamily.ATTACK_TYPE: [
            "phishing",
            "ransomware",
            "supply chain attack",
            "zero-day exploit",
            "DDoS",
            "data breach",
            "APT campaign",
            "credential theft",
            "malware distribution",
            "insider threat",
        ],
        ClassificationFamily.ARTICLE_TYPE: [
            "threat advisory",
            "vulnerability disclosure",
            "incident report",
            "research paper",
            "news article",
            "tool release",
        ],
        ClassificationFamily.TARGET_SECTOR: [
            "finance",
            "healthcare",
            "government",
            "energy",
            "technology",
            "education",
            "telecommunications",
            "manufacturing",
        ],
    }

    def get_labels(self, family: ClassificationFamily) -> list[str]:
        return list(self._FAMILIES.get(family, []))

    def all_families(self) -> list[ClassificationFamily]:
        return list(self._FAMILIES.keys())
