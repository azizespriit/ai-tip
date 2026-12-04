"""Weighted quality scoring for Stage-2 usability assessments."""

from __future__ import annotations

import re

from app.core.config import settings
from app.slices.cti.dto.clean_dto import QualitySignals
from app.slices.cti.services.clean.boilerplate_detection_service import BoilerplateDetectionService
from app.slices.cti.services.clean.truncation_detection_service import TruncationDetectionService

_WORD_RE = re.compile(r"\b[\w-]+\b", re.UNICODE)
_CTI_KEYWORDS = frozenset({
    "cve", "exploit", "ransomware", "malware", "phishing", "apt",
    "ioc", "command-and-control", "zero-day", "vulnerability",
    "backdoor", "threat", "intrusion", "payload", "botnet",
    "credential", "spyware", "trojan", "rootkit", "breach",
    "cybersecurity", "cyber", "infostealer", "proxy", "intercept",
    "data-leak", "hijack", "compromise", "exfiltration", "attack",
})


class QualityScoringService:
    def __init__(
        self,
        truncation_service: TruncationDetectionService,
        boilerplate_service: BoilerplateDetectionService,
    ) -> None:
        self.truncation_service = truncation_service
        self.boilerplate_service = boilerplate_service

    def compute(self, cleaned_text: str) -> QualitySignals:
        text = (cleaned_text or "").strip()
        words = [w.lower() for w in _WORD_RE.findall(text)]
        word_count = len(words)
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        paragraph_count = len(paragraphs)

        is_truncated, truncation_signals = self.truncation_service.detect(text)
        boilerplate_ratio, boilerplate_markers = self.boilerplate_service.detect(text)
        cti_hits = sum(1 for w in words if w in _CTI_KEYWORDS)
        cti_density = (cti_hits / word_count) if word_count else 0.0

        # Sub-scores (0.0 → 1.0)
        word_count_score = min(word_count / 500.0, 1.0)
        paragraph_score = min(paragraph_count / 8.0, 1.0)
        cti_density_score = min(cti_density * 20.0, 1.0)
        truncation_penalty = 0.0 if not is_truncated else 0.3
        boilerplate_penalty = min(boilerplate_ratio * 2.5, 1.0)

        # Weighted composite
        composite = (
            word_count_score * settings.cti_quality_weight_word_count
            + paragraph_score * settings.cti_quality_weight_paragraph_count
            + cti_density_score * settings.cti_quality_weight_cti_density
            - truncation_penalty * settings.cti_quality_weight_truncation
            - boilerplate_penalty * settings.cti_quality_weight_boilerplate
        )
        composite = max(0.0, min(1.0, composite))

        return QualitySignals(
            word_count=word_count,
            paragraph_count=paragraph_count,
            is_truncated=is_truncated,
            truncation_signals=truncation_signals,
            boilerplate_ratio=boilerplate_ratio,
            boilerplate_markers_found=boilerplate_markers,
            cti_keyword_density=cti_density,
            word_count_score=word_count_score,
            paragraph_score=paragraph_score,
            cti_density_score=cti_density_score,
            truncation_penalty=truncation_penalty,
            boilerplate_penalty=boilerplate_penalty,
            composite_score=composite,
        )
