"""Deterministic scoring engine (LLM-free) for threat relevance and risk."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.slices.scoring.constants import (
    ACTIVE_EXPLOITATION_PATTERNS,
    ASSET_CRITICALITY_RELEVANCE_WEIGHT,
    ASSET_CRITICALITY_RISK_POINTS,
    EPSS_SCORE_BUCKETS,
    IOC_RICHNESS_BUCKETS,
    MATCH_CONFIDENCE_BY_TYPE,
    PRODUCT_MATCH_POINTS,
    RELEVANCE_ATTACK_TTP_MATCH_MAX,
    RELEVANCE_CRITICAL_ASSET_MATCH_MAX,
    RELEVANCE_PRODUCT_MATCH_MAX,
    RELEVANCE_SEMANTIC_SIMILARITY_MAX,
    RELEVANCE_SERVICE_MATCH_MAX,
    RELEVANCE_ZONE_MATCH_MAX,
    RISK_ACTIVE_EXPLOITATION_MAX,
    RISK_ASSET_CRITICALITY_MAX,
    RISK_EPSS_HIGH_MAX,
    RISK_IOC_RICHNESS_MAX,
    RISK_KEV_LISTED_MAX,
    RISK_SOURCE_TRUST_MAX,
    SEVERITY_HIGH_MAX,
    SEVERITY_LOW_MAX,
    SEVERITY_MEDIUM_MAX,
    SOURCE_TRUST_POINTS,
)


@dataclass(slots=True)
class CveEvidence:
    cve_id: str
    in_kev: bool
    epss_score: float | None
    cpe_values: list[str]


@dataclass(slots=True)
class IocEvidence:
    ioc_type: str
    value: str


@dataclass(slots=True)
class AttackTechniqueEvidence:
    technique_id: str
    technique_name: str | None


@dataclass(slots=True)
class ArchitectureAssetEvidence:
    asset_id: UUID
    zone_name: str | None
    zone_type: str | None
    asset_name: str
    asset_type: str
    vendor: str | None
    product: str | None
    cpe: str | None
    criticality: str
    services: list[str]


@dataclass(slots=True)
class ArchitectureMatchResult:
    asset_id: UUID | None
    zone_name: str | None
    asset_name: str | None
    match_type: str
    confidence: float
    matched_text: str | None


@dataclass(slots=True)
class ScoreComponent:
    points: float
    max_points: float
    available: bool
    reason: str


@dataclass(slots=True)
class ScoringInput:
    article_id: UUID
    user_id: UUID
    article_text: str
    article_point_id: str | None
    source_trust_level: str | None
    cves: list[CveEvidence]
    iocs: list[IocEvidence]
    attack_techniques: list[AttackTechniqueEvidence]
    assets: list[ArchitectureAssetEvidence]
    zone_names: list[str]
    zone_types: list[str]
    semantic_similarity: float | None


@dataclass(slots=True)
class ScoreComputationResult:
    relevance_score: float
    risk_score: float
    severity_label: str
    score_explanation: str
    score_breakdown: dict
    matches: list[ArchitectureMatchResult]


def compute_scores(payload: ScoringInput) -> ScoreComputationResult:
    text = _normalize(payload.article_text)

    matches = _match_assets(payload=payload, text=text)
    match_type_set = {m.match_type for m in matches}

    relevance_components = _compute_relevance_components(
        payload=payload,
        text=text,
        matches=matches,
        match_type_set=match_type_set,
    )
    risk_components = _compute_risk_components(
        payload=payload,
        text=text,
        matches=matches,
    )

    relevance_score, relevance_raw, relevance_available_max = _normalize_score(relevance_components)
    risk_score, risk_raw, risk_available_max = _normalize_score(risk_components)

    combined = max(relevance_score, risk_score)
    severity = _severity_from_score(combined)

    ticket_candidate = {
        "should_create": severity in {"high", "critical"},
        "sla_hours": 24 if severity == "critical" else 72 if severity == "high" else None,
        "severity": severity,
    }

    breakdown = {
        "relevance": {
            "raw_total": round(relevance_raw, 4),
            "available_max": round(relevance_available_max, 4),
            "normalized": round(relevance_score, 4),
            "components": _component_map(relevance_components),
        },
        "risk": {
            "raw_total": round(risk_raw, 4),
            "available_max": round(risk_available_max, 4),
            "normalized": round(risk_score, 4),
            "components": _component_map(risk_components),
        },
        "severity": {
            "combined_max_score": round(combined, 4),
            "label": severity,
        },
        "architecture_matches": {
            "count": len(matches),
            "types": sorted({m.match_type for m in matches}),
        },
        "ticket_candidate": ticket_candidate,
    }

    explanation = _build_explanation(
        relevance_score=relevance_score,
        risk_score=risk_score,
        severity=severity,
        relevance_components=relevance_components,
        risk_components=risk_components,
        matches=matches,
    )

    return ScoreComputationResult(
        relevance_score=round(relevance_score, 2),
        risk_score=round(risk_score, 2),
        severity_label=severity,
        score_explanation=explanation,
        score_breakdown=breakdown,
        matches=matches,
    )


def _compute_relevance_components(
    *,
    payload: ScoringInput,
    text: str,
    matches: list[ArchitectureMatchResult],
    match_type_set: set[str],
) -> dict[str, ScoreComponent]:
    has_arch_assets = len(payload.assets) > 0
    has_services = any(asset.services for asset in payload.assets)
    has_zones = bool(payload.zone_names or payload.zone_types)

    if not has_arch_assets:
        product_component = ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_PRODUCT_MATCH_MAX,
            available=False,
            reason="No architecture assets available.",
        )
    elif "cpe" in match_type_set:
        product_component = ScoreComponent(
            points=PRODUCT_MATCH_POINTS["cpe"],
            max_points=RELEVANCE_PRODUCT_MATCH_MAX,
            available=True,
            reason="At least one exact CPE match found.",
        )
    elif "product" in match_type_set:
        product_component = ScoreComponent(
            points=PRODUCT_MATCH_POINTS["product"],
            max_points=RELEVANCE_PRODUCT_MATCH_MAX,
            available=True,
            reason="At least one product-name match found.",
        )
    elif "vendor" in match_type_set:
        product_component = ScoreComponent(
            points=PRODUCT_MATCH_POINTS["vendor"],
            max_points=RELEVANCE_PRODUCT_MATCH_MAX,
            available=True,
            reason="At least one vendor match found.",
        )
    else:
        product_component = ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_PRODUCT_MATCH_MAX,
            available=True,
            reason="No product, vendor, or CPE match detected.",
        )

    service_hit = any(m.match_type == "service" for m in matches)
    if not has_services:
        service_component = ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_SERVICE_MATCH_MAX,
            available=False,
            reason="No architecture services available.",
        )
    else:
        service_component = ScoreComponent(
            points=RELEVANCE_SERVICE_MATCH_MAX if service_hit else 0.0,
            max_points=RELEVANCE_SERVICE_MATCH_MAX,
            available=True,
            reason="Service mention found in article." if service_hit else "No architecture service mention detected.",
        )

    zone_hit = _has_zone_overlap(payload=payload, text=text)
    if not has_zones:
        zone_component = ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_ZONE_MATCH_MAX,
            available=False,
            reason="No architecture zones available.",
        )
    else:
        zone_component = ScoreComponent(
            points=RELEVANCE_ZONE_MATCH_MAX if zone_hit else 0.0,
            max_points=RELEVANCE_ZONE_MATCH_MAX,
            available=True,
            reason="Zone/type overlap detected." if zone_hit else "No zone/type overlap detected.",
        )

    attack_component = _compute_attack_component(payload=payload)

    if payload.semantic_similarity is None:
        semantic_component = ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_SEMANTIC_SIMILARITY_MAX,
            available=False,
            reason="Semantic similarity unavailable (missing vectors/collection).",
        )
    else:
        similarity = _clamp(payload.semantic_similarity, 0.0, 1.0)
        semantic_points = similarity * RELEVANCE_SEMANTIC_SIMILARITY_MAX
        semantic_component = ScoreComponent(
            points=semantic_points,
            max_points=RELEVANCE_SEMANTIC_SIMILARITY_MAX,
            available=True,
            reason=f"Cosine similarity={similarity:.3f}.",
        )

    critical_component = _compute_relevance_critical_asset_component(payload=payload, matches=matches)

    return {
        "product_match": product_component,
        "service_match": service_component,
        "zone_match": zone_component,
        "attack_ttp_match": attack_component,
        "semantic_similarity": semantic_component,
        "critical_asset_match": critical_component,
    }


def _compute_risk_components(
    *,
    payload: ScoringInput,
    text: str,
    matches: list[ArchitectureMatchResult],
) -> dict[str, ScoreComponent]:
    has_cves = len(payload.cves) > 0

    kev_hit = any(cve.in_kev for cve in payload.cves)
    kev_component = ScoreComponent(
        points=RISK_KEV_LISTED_MAX if kev_hit else 0.0,
        max_points=RISK_KEV_LISTED_MAX,
        available=has_cves,
        reason="At least one linked CVE is in KEV." if kev_hit else "No linked CVE is in KEV.",
    )

    epss_values = [float(cve.epss_score) for cve in payload.cves if cve.epss_score is not None]
    if not epss_values:
        epss_component = ScoreComponent(
            points=0.0,
            max_points=RISK_EPSS_HIGH_MAX,
            available=False,
            reason="No EPSS score available for linked CVEs.",
        )
    else:
        max_epss = max(epss_values)
        epss_points = 0.0
        for threshold, points in EPSS_SCORE_BUCKETS:
            if max_epss >= threshold:
                epss_points = points
                break
        epss_component = ScoreComponent(
            points=epss_points,
            max_points=RISK_EPSS_HIGH_MAX,
            available=True,
            reason=f"Max EPSS={max_epss:.4f}.",
        )

    if payload.source_trust_level is None:
        source_component = ScoreComponent(
            points=0.0,
            max_points=RISK_SOURCE_TRUST_MAX,
            available=False,
            reason="Source trust level unavailable.",
        )
    else:
        trust = payload.source_trust_level.strip().lower()
        source_points = SOURCE_TRUST_POINTS.get(trust, 0.0)
        source_component = ScoreComponent(
            points=source_points,
            max_points=RISK_SOURCE_TRUST_MAX,
            available=True,
            reason=f"Source trust='{trust}'.",
        )

    active_hit = any(pattern in text for pattern in ACTIVE_EXPLOITATION_PATTERNS)
    active_component = ScoreComponent(
        points=RISK_ACTIVE_EXPLOITATION_MAX if active_hit else 0.0,
        max_points=RISK_ACTIVE_EXPLOITATION_MAX,
        available=bool(text),
        reason="Active exploitation signal detected." if active_hit else "No active exploitation signal detected.",
    )

    ioc_count = len(payload.iocs)
    ioc_points = 0.0
    for threshold, points in IOC_RICHNESS_BUCKETS:
        if ioc_count >= threshold:
            ioc_points = points
            break
    ioc_component = ScoreComponent(
        points=ioc_points,
        max_points=RISK_IOC_RICHNESS_MAX,
        available=True,
        reason=f"IOC count={ioc_count}.",
    )

    criticality_component = _compute_risk_asset_criticality_component(payload=payload, matches=matches)

    return {
        "kev_listed": kev_component,
        "epss_high": epss_component,
        "source_trust": source_component,
        "active_exploitation": active_component,
        "ioc_richness": ioc_component,
        "asset_criticality": criticality_component,
    }


def _compute_attack_component(*, payload: ScoringInput) -> ScoreComponent:
    if not payload.attack_techniques:
        return ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_ATTACK_TTP_MATCH_MAX,
            available=False,
            reason="No ATT&CK techniques extracted for article.",
        )

    architecture_capabilities = _derive_arch_capabilities(payload.assets, payload.zone_types)
    if not architecture_capabilities:
        return ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_ATTACK_TTP_MATCH_MAX,
            available=False,
            reason="No mappable architecture surface capabilities available.",
        )

    matched = False
    for technique in payload.attack_techniques:
        technique_caps = _derive_technique_capabilities(technique)
        if technique_caps.intersection(architecture_capabilities):
            matched = True
            break

    return ScoreComponent(
        points=RELEVANCE_ATTACK_TTP_MATCH_MAX if matched else 0.0,
        max_points=RELEVANCE_ATTACK_TTP_MATCH_MAX,
        available=True,
        reason="Technique-to-surface overlap detected." if matched else "No technique-to-surface overlap detected.",
    )


def _compute_relevance_critical_asset_component(
    *,
    payload: ScoringInput,
    matches: list[ArchitectureMatchResult],
) -> ScoreComponent:
    if not payload.assets:
        return ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_CRITICAL_ASSET_MATCH_MAX,
            available=False,
            reason="No architecture assets available.",
        )
    if not matches:
        return ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_CRITICAL_ASSET_MATCH_MAX,
            available=True,
            reason="No matched assets.",
        )

    asset_by_id = {asset.asset_id: asset for asset in payload.assets}
    weights: list[float] = []
    for match in matches:
        if match.asset_id is None:
            continue
        asset = asset_by_id.get(match.asset_id)
        if asset is None:
            continue
        weights.append(ASSET_CRITICALITY_RELEVANCE_WEIGHT.get(asset.criticality, 0.25))

    if not weights:
        return ScoreComponent(
            points=0.0,
            max_points=RELEVANCE_CRITICAL_ASSET_MATCH_MAX,
            available=True,
            reason="No matched assets with known criticality.",
        )

    avg_weight = sum(weights) / len(weights)
    points = avg_weight * RELEVANCE_CRITICAL_ASSET_MATCH_MAX
    return ScoreComponent(
        points=points,
        max_points=RELEVANCE_CRITICAL_ASSET_MATCH_MAX,
        available=True,
        reason=f"Matched assets criticality-weighted average={avg_weight:.3f}.",
    )


def _compute_risk_asset_criticality_component(
    *,
    payload: ScoringInput,
    matches: list[ArchitectureMatchResult],
) -> ScoreComponent:
    if not payload.assets:
        return ScoreComponent(
            points=0.0,
            max_points=RISK_ASSET_CRITICALITY_MAX,
            available=False,
            reason="No architecture assets available.",
        )
    if not matches:
        return ScoreComponent(
            points=0.0,
            max_points=RISK_ASSET_CRITICALITY_MAX,
            available=True,
            reason="No matched assets.",
        )

    asset_by_id = {asset.asset_id: asset for asset in payload.assets}
    best_points = 0.0
    for match in matches:
        if match.asset_id is None:
            continue
        asset = asset_by_id.get(match.asset_id)
        if asset is None:
            continue
        best_points = max(best_points, ASSET_CRITICALITY_RISK_POINTS.get(asset.criticality, 4.0))

    return ScoreComponent(
        points=best_points,
        max_points=RISK_ASSET_CRITICALITY_MAX,
        available=True,
        reason="Best matched-asset criticality score selected.",
    )


def _normalize_score(components: dict[str, ScoreComponent]) -> tuple[float, float, float]:
    raw_total = sum(component.points for component in components.values())
    available_max = sum(component.max_points for component in components.values() if component.available)
    if available_max <= 0.0:
        return 0.0, raw_total, available_max
    normalized = _clamp((raw_total / available_max) * 100.0, 0.0, 100.0)
    return normalized, raw_total, available_max


def _severity_from_score(score: float) -> str:
    if score <= SEVERITY_LOW_MAX:
        return "low"
    if score <= SEVERITY_MEDIUM_MAX:
        return "medium"
    if score <= SEVERITY_HIGH_MAX:
        return "high"
    return "critical"


def _component_map(components: dict[str, ScoreComponent]) -> dict[str, dict]:
    return {
        name: {
            "points": round(component.points, 4),
            "max_points": round(component.max_points, 4),
            "available": component.available,
            "reason": component.reason,
        }
        for name, component in components.items()
    }


def _build_explanation(
    *,
    relevance_score: float,
    risk_score: float,
    severity: str,
    relevance_components: dict[str, ScoreComponent],
    risk_components: dict[str, ScoreComponent],
    matches: list[ArchitectureMatchResult],
) -> str:
    relevance_lines = _format_component_lines(relevance_components)
    risk_lines = _format_component_lines(risk_components)
    matched_assets = _format_match_lines(matches)

    return (
        f"## Relevance Analysis (Score: {relevance_score:.2f}/100)\n"
        f"{relevance_lines}\n\n"
        f"## Risk Analysis (Score: {risk_score:.2f}/100)\n"
        f"{risk_lines}\n\n"
        f"## Severity: {severity.upper()}\n"
        f"Combined severity is derived from max(relevance, risk).\n\n"
        f"## Matched Assets\n"
        f"{matched_assets}"
    )


def _format_component_lines(components: dict[str, ScoreComponent]) -> str:
    lines: list[str] = []
    for name, component in components.items():
        title = name.replace("_", " ").title()
        availability = "" if component.available else " [unavailable]"
        lines.append(
            f"- **{title}** ({component.points:.2f}/{component.max_points:.2f} pts){availability}: {component.reason}"
        )
    return "\n".join(lines)


def _format_match_lines(matches: list[ArchitectureMatchResult]) -> str:
    if not matches:
        return "- No architecture matches were identified."
    lines: list[str] = []
    for match in matches:
        asset = match.asset_name or "Unknown asset"
        zone = f" in zone '{match.zone_name}'" if match.zone_name else ""
        text = f" | evidence: {match.matched_text}" if match.matched_text else ""
        lines.append(
            f"- **{asset}**{zone} via `{match.match_type}` "
            f"(confidence={match.confidence:.2f}){text}"
        )
    return "\n".join(lines)


def _match_assets(*, payload: ScoringInput, text: str) -> list[ArchitectureMatchResult]:
    cpe_values = {cpe.lower() for cve in payload.cves for cpe in cve.cpe_values if cpe}
    matches: list[ArchitectureMatchResult] = []
    for asset in payload.assets:
        result = _match_single_asset(asset=asset, text=text, cpe_values=cpe_values)
        if result is not None:
            matches.append(result)
    return matches


def _match_single_asset(
    *,
    asset: ArchitectureAssetEvidence,
    text: str,
    cpe_values: set[str],
) -> ArchitectureMatchResult | None:
    if asset.cpe and asset.cpe.strip().lower() in cpe_values:
        return ArchitectureMatchResult(
            asset_id=asset.asset_id,
            zone_name=asset.zone_name,
            asset_name=asset.asset_name,
            match_type="cpe",
            confidence=MATCH_CONFIDENCE_BY_TYPE["cpe"],
            matched_text=asset.cpe,
        )

    if asset.product:
        product_hit = _first_matching_term(text, [asset.product])
        if product_hit:
            return ArchitectureMatchResult(
                asset_id=asset.asset_id,
                zone_name=asset.zone_name,
                asset_name=asset.asset_name,
                match_type="product",
                confidence=MATCH_CONFIDENCE_BY_TYPE["product"],
                matched_text=product_hit,
            )

    service_terms = [term for term in asset.services if term]
    service_hit = _first_matching_term(text, service_terms)
    if service_hit:
        return ArchitectureMatchResult(
            asset_id=asset.asset_id,
            zone_name=asset.zone_name,
            asset_name=asset.asset_name,
            match_type="service",
            confidence=MATCH_CONFIDENCE_BY_TYPE["service"],
            matched_text=service_hit,
        )

    if asset.vendor:
        vendor_hit = _first_matching_term(text, [asset.vendor])
        if vendor_hit:
            return ArchitectureMatchResult(
                asset_id=asset.asset_id,
                zone_name=asset.zone_name,
                asset_name=asset.asset_name,
                match_type="vendor",
                confidence=MATCH_CONFIDENCE_BY_TYPE["vendor"],
                matched_text=vendor_hit,
            )

    keyword_terms = [asset.asset_name, asset.asset_type]
    keyword_hit = _first_matching_term(text, keyword_terms)
    if keyword_hit:
        return ArchitectureMatchResult(
            asset_id=asset.asset_id,
            zone_name=asset.zone_name,
            asset_name=asset.asset_name,
            match_type="technology",
            confidence=MATCH_CONFIDENCE_BY_TYPE["technology"],
            matched_text=keyword_hit,
        )

    return None


def _has_zone_overlap(*, payload: ScoringInput, text: str) -> bool:
    zone_keywords = {
        "dmz": ("dmz", "perimeter", "internet-facing", "internet facing"),
        "internal": ("internal network", "internal segment", "lateral movement", "intranet"),
        "cloud": ("cloud", "aws", "azure", "gcp", "public cloud"),
        "iot": ("iot", "internet of things", "embedded device"),
        "scada": ("scada", "ot network", "industrial control", "ics"),
        "other": ("management network", "back-office network"),
    }

    for zone_name in payload.zone_names:
        if zone_name and zone_name.strip().lower() in text:
            return True
    for zone_type in payload.zone_types:
        for keyword in zone_keywords.get(zone_type, ()):
            if keyword in text:
                return True
    return False


def _derive_arch_capabilities(assets: list[ArchitectureAssetEvidence], zone_types: list[str]) -> set[str]:
    capabilities: set[str] = set()
    zone_type_set = {z.lower() for z in zone_types if z}

    if "dmz" in zone_type_set:
        capabilities.add("public_facing")
    if "cloud" in zone_type_set:
        capabilities.add("cloud")

    for asset in assets:
        asset_type = (asset.asset_type or "").strip().lower()
        asset_name = (asset.asset_name or "").strip().lower()
        services = {service.strip().lower() for service in asset.services if service}

        if asset_type in {"web_app", "api_gateway", "proxy", "waf"}:
            capabilities.update({"public_facing", "web_app"})
        if asset_type in {"iam", "ad", "vpn"}:
            capabilities.add("identity")
        if asset_type in {"endpoint", "server"}:
            capabilities.add("endpoint")
        if asset_type == "database":
            capabilities.add("database")
        if asset_type == "container_platform":
            capabilities.add("container")
        if asset_type in {"mail_gateway"}:
            capabilities.add("email")

        if any(svc in services for svc in {"http", "https", "apache", "nginx", "iis"}):
            capabilities.update({"public_facing", "web_app"})
        if any(svc in services for svc in {"rdp", "ssh", "vpn"}):
            capabilities.add("remote_access")
        if any(svc in services for svc in {"ldap", "kerberos", "saml", "oauth2", "sso"}):
            capabilities.add("identity")
        if any(svc in services for svc in {"smtp", "imap", "pop3"}):
            capabilities.add("email")
        if any(svc in services for svc in {"sql", "postgresql", "mysql", "mssql"}):
            capabilities.add("database")
        if "mail" in asset_name:
            capabilities.add("email")

    return capabilities


def _derive_technique_capabilities(technique: AttackTechniqueEvidence) -> set[str]:
    technique_id = (technique.technique_id or "").strip().upper()
    name = (technique.technique_name or "").strip().lower()
    text = f"{technique_id} {name}"
    capabilities: set[str] = set()

    if technique_id == "T1190" or "public-facing" in text or "exploit public-facing" in text:
        capabilities.add("public_facing")
    if "credential" in text or "valid accounts" in text or "kerberos" in text or technique_id in {"T1078", "T1558"}:
        capabilities.add("identity")
    if "phishing" in text or "email" in text:
        capabilities.add("email")
    if "remote service" in text or "rdp" in text or "ssh" in text or "vpn" in text:
        capabilities.add("remote_access")
    if "database" in text or "sql" in text:
        capabilities.add("database")
    if "cloud" in text:
        capabilities.add("cloud")
    if "container" in text:
        capabilities.add("container")
    if "powershell" in text or "command and scripting interpreter" in text or "windows command shell" in text:
        capabilities.add("endpoint")
    if "web" in text:
        capabilities.add("web_app")

    return capabilities


def _first_matching_term(text: str, terms: list[str]) -> str | None:
    for term in terms:
        normalized_term = _normalize(term)
        if len(normalized_term) < 3:
            continue
        if normalized_term in text:
            return term
    return None


def _normalize(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.strip().lower().split())


def _clamp(value: float, low: float, high: float) -> float:
    if value < low:
        return low
    if value > high:
        return high
    return value
