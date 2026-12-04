"""Keyword-based deterministic fallback for article classification."""

from __future__ import annotations

from app.slices.cti.dto.extract_dto import ClassificationRecord
from app.slices.cti.enums import ClassificationFamily

_KEYWORD_MAP: dict[ClassificationFamily, dict[str, list[str]]] = {
    ClassificationFamily.ATTACK_TYPE: {
        "phishing": ["phishing", "spearphishing", "vishing", "smishing"],
        "ransomware": ["ransomware", "ransom note", "file encryption", "data encrypted for impact"],
        "supply chain attack": ["supply chain", "dependency confusion", "trojanized update"],
        "zero-day exploit": ["zero-day", "0-day", "zero day"],
        "DDoS": ["ddos", "denial of service", "botnet flood"],
        "data breach": ["data breach", "data leak", "exfiltration"],
        "APT campaign": ["apt", "advanced persistent threat", "nation-state"],
        "credential theft": ["credential dump", "credential theft", "brute force", "password spray"],
        "malware distribution": ["malware", "trojan", "backdoor", "loader"],
        "insider threat": ["insider threat", "rogue employee"],
    },
    ClassificationFamily.ARTICLE_TYPE: {
        "threat advisory": ["advisory", "security advisory", "threat alert"],
        "vulnerability disclosure": ["vulnerability", "cve-", "disclosure", "patch tuesday"],
        "incident report": ["incident", "breach", "compromise", "post-mortem"],
        "research paper": ["research", "analysis", "deep dive", "whitepaper"],
        "news article": ["reported", "according to", "news"],
        "tool release": ["tool release", "open source tool", "released a tool"],
    },
    ClassificationFamily.TARGET_SECTOR: {
        "finance": ["banking", "financial", "fintech", "payment"],
        "healthcare": ["healthcare", "hospital", "medical", "patient data"],
        "government": ["government", "federal", "agency", "military"],
        "energy": ["energy", "oil", "gas", "utility", "power grid"],
        "technology": ["tech", "software", "saas", "cloud provider"],
        "education": ["university", "school", "education", "academic"],
        "telecommunications": ["telecom", "telco", "isp", "carrier"],
        "manufacturing": ["manufacturing", "industrial", "ics", "scada", "ot"],
    },
}


class DeterministicClassifierFallbackService:
    """Keyword scan fallback when the zero-shot model is unavailable."""

    def classify(self, text: str) -> list[ClassificationRecord]:
        if not text:
            return []
        lowered = text.lower()
        records: list[ClassificationRecord] = []

        for family, label_keywords in _KEYWORD_MAP.items():
            scored: list[tuple[str, float]] = []
            for label, keywords in label_keywords.items():
                hits = sum(1 for kw in keywords if kw in lowered)
                if hits > 0:
                    score = min(0.65, 0.30 + hits * 0.10)
                    scored.append((label, score))
            scored.sort(key=lambda x: -x[1])
            for rank, (label, score) in enumerate(scored[:3], start=1):
                records.append(
                    ClassificationRecord(
                        label=label,
                        score=score,
                        taxonomy_family=family,
                        classification_model="deterministic_fallback",
                        rank=rank,
                    )
                )
        return records
