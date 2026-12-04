"""Language detection gate for Stage-2 (configurable supported languages)."""

from __future__ import annotations

import re

from app.core.config import settings
from app.slices.cti.dto.clean_dto import LanguageResult

_WORD_RE = re.compile(r"\b[a-zA-Z][a-zA-Z'-]*\b")
_MIN_WORDS_FOR_LANGDETECT = 12
_ENGLISH_HINT_WORDS = frozenset({
    "the", "and", "for", "with", "this", "that", "from",
    "was", "are", "has", "have", "been", "its", "which", "but",
    "attack", "malware", "vulnerability", "security", "campaign",
    "ransomware", "exploit", "threat", "breach", "patched",
    "disclosed", "report", "researchers", "discovered", "update",
    "software", "critical", "server", "network", "data",
})
# Patterns that confuse langdetect: CVEs, hashes, IPs, URLs, base64
_NOISE_RE = re.compile(
    r"CVE-\d{4}-\d{4,7}"            # CVE IDs
    r"|https?://\S+"                 # URLs
    r"|\b[0-9a-fA-F]{32,}\b"        # hashes (MD5/SHA)
    r"|\b\d{1,3}(?:\.\d{1,3}){3}\b" # IPv4
    r"|\b[A-Za-z0-9+/]{20,}={0,2}\b"  # base64-ish
)

_LANGDETECT_SEEDED = False


class LanguageDetectionService:
    def detect(self, text: str) -> LanguageResult:
        sample = (text or "").strip()
        if not sample:
            return LanguageResult(language="unknown", confidence=0.0)

        words = self._words(sample)
        if len(words) < _MIN_WORDS_FOR_LANGDETECT:
            lang = self._heuristic_detect_short(sample, words)
            return LanguageResult(language=lang, confidence=0.75 if lang != "unknown" else 0.0)

        try:
            import langdetect  # type: ignore[import-not-found]
        except Exception:  # noqa: BLE001
            lang = self._heuristic_detect(sample, words)
            return LanguageResult(language=lang, confidence=0.75 if lang != "unknown" else 0.0)

        # Make langdetect deterministic
        global _LANGDETECT_SEEDED  # noqa: PLW0603
        if not _LANGDETECT_SEEDED:
            langdetect.DetectorFactory.seed = 0
            _LANGDETECT_SEEDED = True

        # Strip technical noise that confuses the detector
        cleaned_sample = _NOISE_RE.sub(" ", sample)

        try:
            results = langdetect.detect_langs(cleaned_sample)
            if results:
                top = results[0]
                conf = round(top.prob, 4)
                lang = str(top.lang)
                h_lang = self._heuristic_detect(sample, words)
                # If langdetect says non-English but heuristic says English,
                # trust the heuristic — CTI jargon is mostly ASCII English
                if lang not in settings.cti_supported_languages and h_lang == "en":
                    return LanguageResult(language="en", confidence=max(conf, 0.75))
                # If langdetect says correct language but with low confidence,
                # and heuristic confirms it, boost confidence above threshold
                if lang in settings.cti_supported_languages and conf < settings.cti_language_min_confidence:
                    if h_lang == lang:
                        return LanguageResult(language=lang, confidence=max(conf, 0.75))
                return LanguageResult(language=lang, confidence=conf)
            return LanguageResult(language="unknown", confidence=0.0)
        except Exception:  # noqa: BLE001
            lang = self._heuristic_detect(sample, words)
            return LanguageResult(language=lang, confidence=0.75 if lang != "unknown" else 0.0)

    def is_supported(self, result: LanguageResult) -> bool:
        supported = settings.cti_supported_languages
        min_conf = settings.cti_language_min_confidence
        return (
            result.language in supported
            and result.confidence >= min_conf
        )

    def _heuristic_detect(self, text: str, words: list[str] | None = None) -> str:
        words = words if words is not None else self._words(text)
        if not words:
            return "unknown"
        hits = sum(1 for word in words if word in _ENGLISH_HINT_WORDS)
        if hits >= 3:
            return "en"
        ascii_ratio = sum(1 for ch in text if ord(ch) < 128) / max(len(text), 1)
        return "en" if ascii_ratio >= 0.95 and hits >= 1 else "unknown"

    def _heuristic_detect_short(self, text: str, words: list[str]) -> str:
        if not words:
            return "unknown"
        hits = sum(1 for word in words if word in _ENGLISH_HINT_WORDS)
        ascii_ratio = sum(1 for ch in text if ord(ch) < 128) / max(len(text), 1)
        if hits >= 2 and ascii_ratio >= 0.9:
            return "en"
        if hits >= 1 and ascii_ratio >= 0.93:
            return "en"
        # Pure ASCII content with enough words is very likely English
        if ascii_ratio >= 0.97 and len(words) >= 5:
            return "en"
        return "unknown"

    def _words(self, text: str) -> list[str]:
        return [word.lower() for word in _WORD_RE.findall(text)]
