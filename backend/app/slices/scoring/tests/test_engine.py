from __future__ import annotations

from uuid import uuid4

from app.slices.scoring.engine import (
    ArchitectureAssetEvidence,
    AttackTechniqueEvidence,
    CveEvidence,
    IocEvidence,
    ScoringInput,
    _severity_from_score,
    compute_scores,
)


def _asset(
    *,
    name: str = "api-gateway",
    asset_type: str = "api_gateway",
    vendor: str | None = "acme",
    product: str | None = "acme gateway",
    cpe: str | None = None,
    criticality: str = "critical",
    services: list[str] | None = None,
    zone_name: str = "internet edge",
    zone_type: str = "dmz",
) -> ArchitectureAssetEvidence:
    return ArchitectureAssetEvidence(
        asset_id=uuid4(),
        zone_name=zone_name,
        zone_type=zone_type,
        asset_name=name,
        asset_type=asset_type,
        vendor=vendor,
        product=product,
        cpe=cpe,
        criticality=criticality,
        services=services or ["https"],
    )


def _payload(**overrides) -> ScoringInput:
    base = ScoringInput(
        article_id=uuid4(),
        user_id=uuid4(),
        article_text=(
            "Active exploitation observed against Acme Gateway in internet edge dmz using https service."
        ),
        article_point_id="article-point-1",
        source_trust_level="high",
        cves=[],
        iocs=[],
        attack_techniques=[],
        assets=[],
        zone_names=[],
        zone_types=[],
        semantic_similarity=0.0,
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def test_product_match_component_scores_exact_cpe() -> None:
    cpe = "cpe:2.3:a:acme:gateway:1.0:*:*:*:*:*:*:*"
    payload = _payload(
        cves=[CveEvidence(cve_id="CVE-1", in_kev=False, epss_score=None, cpe_values=[cpe])],
        assets=[_asset(cpe=cpe)],
        zone_names=["internet edge"],
        zone_types=["dmz"],
    )
    result = compute_scores(payload)
    component = result.score_breakdown["relevance"]["components"]["product_match"]
    assert component["points"] == 25.0


def test_service_and_zone_components_score_when_matched() -> None:
    payload = _payload(
        assets=[_asset(product=None, vendor=None, services=["https", "ssh"])],
        zone_names=["internet edge"],
        zone_types=["dmz"],
    )
    result = compute_scores(payload)
    relevance = result.score_breakdown["relevance"]["components"]
    assert relevance["service_match"]["points"] == 15.0
    assert relevance["zone_match"]["points"] == 15.0


def test_attack_ttp_component_uses_deterministic_surface_mapping() -> None:
    payload = _payload(
        assets=[_asset(asset_type="web_app", services=["https"])],
        zone_names=["internet edge"],
        zone_types=["dmz"],
        attack_techniques=[
            AttackTechniqueEvidence(
                technique_id="T1190",
                technique_name="Exploit Public-Facing Application",
            )
        ],
    )
    result = compute_scores(payload)
    component = result.score_breakdown["relevance"]["components"]["attack_ttp_match"]
    assert component["points"] == 10.0


def test_semantic_similarity_component_scales_points() -> None:
    payload = _payload(
        assets=[_asset()],
        zone_names=["internet edge"],
        zone_types=["dmz"],
        semantic_similarity=0.6,
    )
    result = compute_scores(payload)
    component = result.score_breakdown["relevance"]["components"]["semantic_similarity"]
    assert component["points"] == 9.0


def test_critical_asset_components_use_matched_asset_criticality() -> None:
    payload = _payload(
        article_text="Acme gateway exploit via https",
        assets=[_asset(criticality="critical"), _asset(name="db-main", criticality="low", services=["postgresql"])],
        zone_names=["internet edge"],
        zone_types=["dmz"],
    )
    result = compute_scores(payload)
    relevance = result.score_breakdown["relevance"]["components"]["critical_asset_match"]
    risk = result.score_breakdown["risk"]["components"]["asset_criticality"]
    assert relevance["points"] > 0.0
    assert risk["points"] == 15.0


def test_risk_components_cover_kev_epss_source_active_and_ioc_richness() -> None:
    payload = _payload(
        source_trust_level="medium",
        cves=[CveEvidence(cve_id="CVE-1", in_kev=True, epss_score=0.33, cpe_values=[])],
        iocs=[
            IocEvidence(ioc_type="domain", value="a.example"),
            IocEvidence(ioc_type="ipv4", value="1.1.1.1"),
            IocEvidence(ioc_type="url", value="http://b.example"),
        ],
        assets=[_asset()],
        zone_names=["internet edge"],
        zone_types=["dmz"],
    )
    result = compute_scores(payload)
    risk = result.score_breakdown["risk"]["components"]
    assert risk["kev_listed"]["points"] == 25.0
    assert risk["epss_high"]["points"] == 15.0
    assert risk["source_trust"]["points"] == 10.0
    assert risk["active_exploitation"]["points"] == 15.0
    assert risk["ioc_richness"]["points"] == 7.0


def test_missing_data_normalization_excludes_unavailable_components() -> None:
    payload = _payload(
        article_text="Active exploitation confirmed in the wild.",
        source_trust_level=None,
        cves=[],
        iocs=[IocEvidence(ioc_type="domain", value="x.example") for _ in range(5)],
        assets=[],
        zone_names=[],
        zone_types=[],
        semantic_similarity=None,
    )
    result = compute_scores(payload)
    risk = result.score_breakdown["risk"]
    assert risk["components"]["kev_listed"]["available"] is False
    assert risk["components"]["epss_high"]["available"] is False
    assert risk["components"]["source_trust"]["available"] is False
    assert risk["available_max"] == 25.0
    assert result.risk_score == 100.0


def test_severity_boundaries_are_exact() -> None:
    assert _severity_from_score(39.0) == "low"
    assert _severity_from_score(40.0) == "medium"
    assert _severity_from_score(69.0) == "medium"
    assert _severity_from_score(70.0) == "high"
    assert _severity_from_score(84.0) == "high"
    assert _severity_from_score(85.0) == "critical"


def test_explanation_includes_expected_sections() -> None:
    payload = _payload(assets=[_asset()], zone_names=["internet edge"], zone_types=["dmz"])
    result = compute_scores(payload)
    explanation = result.score_explanation
    assert "Relevance Analysis" in explanation
    assert "Risk Analysis" in explanation
    assert "Severity:" in explanation
    assert "Matched Assets" in explanation


def test_match_priority_cpe_then_product_then_service_then_vendor_then_keyword() -> None:
    cpe = "cpe:2.3:a:acme:gateway:1.0:*:*:*:*:*:*:*"
    text = "Acme gateway exposes https in dmz."
    payload_cpe = _payload(
        article_text=text,
        cves=[CveEvidence(cve_id="CVE-1", in_kev=False, epss_score=None, cpe_values=[cpe])],
        assets=[_asset(cpe=cpe)],
    )
    assert compute_scores(payload_cpe).matches[0].match_type == "cpe"

    payload_product = _payload(article_text=text, assets=[_asset(cpe="cpe:2.3:a:other:asset:1.0")])
    assert compute_scores(payload_product).matches[0].match_type == "product"

    payload_service = _payload(
        article_text="This bulletin only mentions https.",
        assets=[_asset(product=None, vendor=None, services=["https"])],
    )
    assert compute_scores(payload_service).matches[0].match_type == "service"

    payload_vendor = _payload(
        article_text="Acme announced a security advisory.",
        assets=[_asset(product=None, vendor="acme", services=["rdp"])],
    )
    assert compute_scores(payload_vendor).matches[0].match_type == "vendor"

    payload_keyword = _payload(
        article_text="api-gateway is impacted.",
        assets=[_asset(product=None, vendor=None, services=["rdp"])],
    )
    assert compute_scores(payload_keyword).matches[0].match_type == "technology"
