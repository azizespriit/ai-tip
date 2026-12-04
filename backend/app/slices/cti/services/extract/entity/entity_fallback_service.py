"""Regex-based fallback entity extraction for when SecureBERT is unavailable."""

from __future__ import annotations

import re

from app.slices.cti.dto.extract_dto import EntityRecord
from app.slices.cti.enums import EntityStatus, EntityType

_KNOWN_THREAT_ACTORS: tuple[str, ...] = (
    "APT28", "APT29", "APT41", "Lazarus Group", "Turla", "Sandworm",
    "Cozy Bear", "Fancy Bear", "Charming Kitten", "Kimsuky", "Hafnium",
    "Nobelium", "Lapsus$", "FIN7", "FIN11", "TA505", "Gamaredon",
    "Conti", "DarkSide", "REvil", "BlackCat", "LockBit", "Cl0p",
    "Scattered Spider", "Star Blizzard", "Midnight Blizzard",
    "Volt Typhoon", "Salt Typhoon", "Silk Typhoon",
)

_KNOWN_MALWARE: tuple[str, ...] = (
    "Emotet", "TrickBot", "Cobalt Strike", "Mimikatz", "QakBot",
    "IcedID", "BazarLoader", "Dridex", "Agent Tesla", "FormBook",
    "RedLine", "Raccoon Stealer", "AsyncRAT", "njRAT", "RemcosRAT",
    "PlugX", "ShadowPad", "BlackMatter", "Ryuk", "WannaCry",
    "NotPetya", "Stuxnet", "Pegasus",
)

_CVE_RE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)


class ThreatEntityFallbackService:
    """Regex/keyword fallback for entity extraction when NER model is down."""

    def extract(self, text: str) -> list[EntityRecord]:
        if not text:
            return []
        results: list[EntityRecord] = []
        seen: set[str] = set()

        for name in _KNOWN_THREAT_ACTORS:
            if name.lower() in text.lower() and name.lower() not in seen:
                seen.add(name.lower())
                results.append(
                    EntityRecord(
                        entity_type=EntityType.THREAT_ACTOR,
                        value=name,
                        normalized_value=name.strip(),
                        confidence=0.60,
                        extraction_model="deterministic_fallback",
                        status=EntityStatus.NEEDS_REVIEW,
                    )
                )

        for name in _KNOWN_MALWARE:
            if name.lower() in text.lower() and name.lower() not in seen:
                seen.add(name.lower())
                results.append(
                    EntityRecord(
                        entity_type=EntityType.MALWARE,
                        value=name,
                        normalized_value=name.strip(),
                        confidence=0.60,
                        extraction_model="deterministic_fallback",
                        status=EntityStatus.NEEDS_REVIEW,
                    )
                )

        for match in _CVE_RE.finditer(text):
            cve_id = match.group(0).upper()
            if cve_id.lower() not in seen:
                seen.add(cve_id.lower())
                results.append(
                    EntityRecord(
                        entity_type=EntityType.VULNERABILITY,
                        value=cve_id,
                        normalized_value=cve_id,
                        confidence=0.90,
                        extraction_model="deterministic_fallback",
                        status=EntityStatus.ACCEPTED,
                        span_start=match.start(),
                        span_end=match.end(),
                    )
                )
        return results
