from __future__ import annotations

from app.slices.cti.clients.classifier_client import ClassifierClient
from app.slices.cti.services.extract.article_classification_service import ArticleClassificationService
from app.slices.cti.services.extract.attack_mapping_service import AttackMappingService
from app.slices.cti.services.extract.evidence_extraction_service import EvidenceExtractionService
from app.slices.cti.services.extract.ioc_extraction_service import IocExtractionService
from app.slices.cti.services.extract.ioc_normalization_service import IocNormalizationService
from app.slices.cti.services.extract.ioc_validation_service import IocValidationService


class _BrokenClassifierClient:
    def classify(self, text: str):  # noqa: ARG002
        raise RuntimeError("classifier unavailable")


def test_ioc_refang_and_normalize_values() -> None:
    service = IocNormalizationService()
    text = "hxxps://evil[.]example/path and admin[@]example[.]com with CVE-2026-1234"
    refanged = service.refang_text(text)
    assert "https://evil.example/path" in refanged
    assert "admin@example.com" in refanged
    assert service.normalize_value(ioc_type="cve", value="cve-2026-1234") == "CVE-2026-1234"
    assert service.normalize_value(ioc_type="sha256", value="AA" * 32) == ("aa" * 32)


def test_ioc_extraction_validation_and_whitelist_behavior() -> None:
    normalization = IocNormalizationService()
    extraction = IocExtractionService(normalization_service=normalization)
    validation = IocValidationService()
    text = (
        "Indicators: hxxps://evil[.]example/path, evil[.]example, 8.8.8.8, "
        "CVE-2026-9999, admin[@]example[.]com, and hash "
        "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    )
    candidates = extraction.extract(text)
    normalized = [
        (
            candidate.ioc_type,
            normalization.normalize_value(ioc_type=candidate.ioc_type, value=candidate.value),
        )
        for candidate in candidates
    ]
    validated = [
        (ioc_type, value, validation.is_whitelisted(ioc_type=ioc_type, value=value))
        for ioc_type, value in normalized
        if validation.is_valid(ioc_type=ioc_type, value=value)
    ]

    assert ("url", "https://evil.example/path") in [(ioc_type, value) for ioc_type, value, _ in validated]
    assert ("cve", "CVE-2026-9999") in [(ioc_type, value) for ioc_type, value, _ in validated]
    assert any(ioc_type == "ipv4" and whitelisted for ioc_type, _, whitelisted in validated)


def test_ioc_domain_tld_validation_rejects_file_extension_domains() -> None:
    validation = IocValidationService()
    assert validation.is_valid(ioc_type="domain", value="payload.dll") is False
    assert validation.is_valid(ioc_type="url", value="https://payload.dll/update") is False
    assert validation.is_valid(ioc_type="domain", value="evil.example") is True


def test_attack_mapping_prefers_evidence_spans() -> None:
    service = AttackMappingService(evidence_service=EvidenceExtractionService())
    text = "The actor used spearphishing and then credential dump tooling for lateral movement."
    results = service.map_content(text=text)
    assert results
    assert all(item.mapping_method == "evidence" for item in results)
    assert any(item.technique_id == "T1566" for item in results)


def test_attack_mapping_password_spray_uses_t1110_subtechnique() -> None:
    service = AttackMappingService(evidence_service=EvidenceExtractionService())
    text = "The actor ran a password spraying campaign against VPN user accounts."
    results = service.map_content(text=text)
    technique_ids = {item.technique_id for item in results}
    assert "T1110.003" in technique_ids
    assert "T1003" not in technique_ids


def test_attack_mapping_keyword_fallback_when_no_evidence(monkeypatch) -> None:
    evidence_service = EvidenceExtractionService()
    monkeypatch.setattr(evidence_service, "find", lambda **kwargs: None)
    service = AttackMappingService(evidence_service=evidence_service)
    text = "The incident includes phishing activity against finance users."
    results = service.map_content(text=text)
    assert results
    assert all(item.mapping_method == "keyword_fallback" for item in results)


def test_classifier_fallback_to_other_on_failure() -> None:
    service = ArticleClassificationService(classifier_client=_BrokenClassifierClient())
    results = service.classify("sample text")
    assert len(results) == 1
    assert results[0].label == "Other"
    assert results[0].score <= 0.1


def test_classifier_keyword_expansion_detects_supply_chain() -> None:
    service = ArticleClassificationService(classifier_client=ClassifierClient())
    text = (
        "The incident abused a compromised update and poisoned GitHub Action in the build pipeline, "
        "causing a major supply chain compromise."
    )
    results = service.classify(text)
    assert any(result.label == "Supply Chain" for result in results)


def test_classifier_no_signal_other_score_is_conservative() -> None:
    service = ArticleClassificationService(classifier_client=ClassifierClient())
    results = service.classify("Weather forecast and football schedule for next weekend.")
    assert len(results) == 1
    assert results[0].label == "Other"
    assert results[0].score <= 0.1
