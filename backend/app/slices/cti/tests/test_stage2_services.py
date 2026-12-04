from __future__ import annotations

import pytest

from app.slices.cti.services.clean.article_body_extraction_service import (
    CONTENT_KIND_API_PAYLOAD,
    CONTENT_KIND_HTML_ARTICLE,
    CONTENT_KIND_POOR_CONTENT,
    CONTENT_KIND_RSS_SUMMARY,
    ArticleBodyExtractionService,
)
from app.slices.cti.services.clean.content_hash_service import ContentHashService
from app.slices.cti.services.clean.content_quality_service import (
    USABILITY_DEGRADED,
    USABILITY_REJECTED,
    USABILITY_USABLE,
    ContentQualityService,
)
from app.slices.cti.services.clean.language_detection_service import LanguageDetectionService
from app.slices.cti.services.clean.text_normalization_service import TextNormalizationService


def test_content_kind_detection_variants() -> None:
    service = ArticleBodyExtractionService()
    assert (
        service.detect_content_kind(
            raw_content="<html><body><p>Test article</p></body></html>",
            summary=None,
            raw_payload=None,
            content_type="text/html",
        )
        == CONTENT_KIND_HTML_ARTICLE
    )
    assert (
        service.detect_content_kind(
            raw_content=None,
            summary="This is an rss summary with enough words to be treated as summary content for stage two path.",
            raw_payload=None,
            content_type="application/xml",
        )
        == CONTENT_KIND_RSS_SUMMARY
    )
    assert (
        service.detect_content_kind(
            raw_content=None,
            summary=None,
            raw_payload={"cve": "CVE-2026-0001"},
            content_type="application/json",
        )
        == CONTENT_KIND_API_PAYLOAD
    )
    assert (
        service.detect_content_kind(
            raw_content="short",
            summary=None,
            raw_payload=None,
            content_type="text/plain",
        )
        == CONTENT_KIND_POOR_CONTENT
    )


def test_extractor_fallback_order(monkeypatch) -> None:
    service = ArticleBodyExtractionService()
    monkeypatch.setattr(service, "_extract_with_trafilatura", lambda html: "short")
    monkeypatch.setattr(service, "_extract_with_readability", lambda html: " ".join(["readability"] * 90))
    monkeypatch.setattr(service, "_extract_with_dom", lambda html: " ".join(["dom"] * 120))

    result = service.extract(content_kind=CONTENT_KIND_HTML_ARTICLE, raw_content="<html></html>", summary=None)
    assert result.cleaner_used == "readability-lxml"
    assert result.fallback_path == ["trafilatura", "readability-lxml"]


def test_extractor_reaches_dom_fallback(monkeypatch) -> None:
    service = ArticleBodyExtractionService()
    monkeypatch.setattr(service, "_extract_with_trafilatura", lambda html: "")
    monkeypatch.setattr(service, "_extract_with_readability", lambda html: "tiny")
    monkeypatch.setattr(service, "_extract_with_dom", lambda html: " ".join(["dom"] * 90))

    result = service.extract(content_kind=CONTENT_KIND_HTML_ARTICLE, raw_content="<html></html>", summary=None)
    assert result.cleaner_used == "dom-fallback"
    assert result.fallback_path == ["trafilatura", "readability-lxml", "dom-fallback"]


def test_text_normalization_preserves_structure() -> None:
    service = TextNormalizationService()
    source = "  CVE-2026-0001   exploit  \n\n  - ioc.example.com   \n\t\nline  three   "
    normalized = service.normalize(source)
    assert "CVE-2026-0001 exploit" in normalized
    assert "- ioc.example.com" in normalized
    assert "\n\n" in normalized


def test_language_gate_detects_english_and_rejects_non_english() -> None:
    service = LanguageDetectionService()
    english = "The malware campaign uses phishing and exploit chains to deploy ransomware payloads."
    non_english = "Bonjour tout le monde ceci est un texte de test en francais sans mots anglais dominants."

    assert service.is_supported(service.detect(english)) is True
    assert service.is_supported(service.detect(non_english)) is False


def test_language_detection_short_text_min_words_threshold() -> None:
    service = LanguageDetectionService()
    assert service.detect("APT29") == "unknown"
    assert service.detect("Security attack malware") == "en"


def test_quality_threshold_profile_conservative() -> None:
    service = ContentQualityService()
    usable_text = "\n\n".join(
        [
            " ".join(["security"] * 55),
            " ".join(["malware"] * 55),
            " ".join(["cve"] * 55),
        ]
    )
    degraded_text = " ".join(["threat"] * 90)
    rejected_text = " ".join(["tiny"] * 20)

    usable = service.compute(usable_text)
    degraded = service.compute(degraded_text)
    rejected = service.compute(rejected_text)

    assert service.decide_usability(usable) == USABILITY_USABLE
    assert service.decide_usability(degraded) == USABILITY_DEGRADED
    assert service.decide_usability(rejected) == USABILITY_REJECTED


def test_content_hash_is_stable_on_canonical_text() -> None:
    service = ContentHashService()
    a = "line one \n\n line two"
    b = "line one\n\nline two   "
    assert service.compute(a) == service.compute(b)
