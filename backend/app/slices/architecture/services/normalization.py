"""Validation and normalization for staged extraction outputs."""

from __future__ import annotations

import re

from pydantic import ValidationError

from app.slices.architecture.constants import ALLOWED_ZONE_TYPES, CANONICAL_ASSET_TYPE_MAP
from app.slices.architecture.schemas import CanonicalArchitectureProfile
from app.slices.architecture.services.extraction_constants import (
    CANONICAL_ASSET_TYPES,
    CANONICAL_ASSET_TYPES_BY_LOWER,
    CRITICALITY_VALUES,
)
from app.slices.architecture.services.extraction_models import CandidateZone, ZoneAssetsResult
from app.slices.architecture.services.text_utils import (
    is_evidence_supported,
    none_if_empty,
    normalize_evidence_items,
    normalize_for_match,
    normalize_string_list,
    slugify,
    tokenize,
)

SYNTHETIC_ASSET_NAME_PATTERN = re.compile(r"^(asset|host|node|device|instance|machine|vm|server|item)[-_]\d{1,3}$", re.IGNORECASE)
FLOW_LABEL_PATTERN = re.compile(r"^flow\s*\d+\s*:", re.IGNORECASE)
ASSET_LABEL_PREFIX = "asset:"
TYPE_LABEL_PREFIX = "type:"

GENERIC_ASSET_NAME_TOKENS = {
    "asset",
    "host",
    "server",
    "database",
    "db",
    "waf",
    "gateway",
    "api",
    "firewall",
    "siem",
    "endpoint",
    "proxy",
    "vpn",
    "cache",
    "queue",
    "storage",
    "container",
    "kubernetes",
    "k8s",
    "iam",
    "ad",
    "ids",
    "ips",
    "lb",
    "bastion",
    "mail",
    "app",
    "service",
    "web",
    "application",
}

ASSET_NAME_EVIDENCE_ALIASES = {
    "secrets manager": {
        "secrets manager",
        "secret manager",
        "secrets management",
        "secret store",
        "vault",
        "key vault",
        "kms",
        "key management",
    },
    "identity provider": {
        "identity provider",
        "idp",
        "sso",
        "oauth",
        "oidc",
        "authentication",
    },
}

ASSET_TYPE_EVIDENCE_ALIASES = {
    "IAM": {
        "iam",
        "identity",
        "identity provider",
        "idp",
        "sso",
        "oauth",
        "oidc",
        "vault",
        "key vault",
        "kms",
        "secrets",
        "key management",
    },
}

CONTROL_STOP_TOKENS = {"control", "controls", "security"}
CONTROL_LABEL_NORMALIZATION_MAP = {
    "role-based access control": "access control",
    "role based access control": "access control",
    "rbac": "access control",
    "least privilege": "least privilege access",
    "least-privilege": "least privilege access",
    "anti-ddos": "anti-DDoS",
    "ddos protection": "anti-DDoS",
    "dos protection": "anti-DDoS",
    "oauth tokens": "scoped OAuth tokens",
    "scoped oauth token": "scoped OAuth tokens",
}
CONTROL_EVIDENCE_ALIASES = {
    "access control": {"access control", "access controls", "least privilege access", "least privilege"},
    "least privilege access": {"least privilege access", "least privilege", "access control", "access controls"},
    "network segmentation": {"network segmentation", "segmented", "segmentation", "trust boundaries"},
    "anti-ddos": {"anti-ddos", "ddos protection", "dos protection"},
    "mtls": {"mtls", "m tls"},
    "waf": {"waf", "web application firewall"},
    "scoped oauth tokens": {"scoped oauth tokens", "oauth token", "oauth tokens", "oidc"},
    "endpoint security": {"endpoint security", "edr"},
    "monitoring": {"monitoring", "observability"},
    "tls 1.3": {"tls 1.3", "tls1.3"},
}


def _coerce_evidence_to_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def coerce_canonical_profile_evidence_lists(profile_payload: dict) -> dict:
    if not isinstance(profile_payload, dict):
        return {}

    payload = dict(profile_payload)
    for section in ("zones", "assets", "services"):
        rows = payload.get(section)
        if not isinstance(rows, list):
            payload[section] = []
            continue

        coerced_rows: list[dict] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            current = dict(row)
            current["evidence"] = _coerce_evidence_to_list(current.get("evidence"))
            coerced_rows.append(current)
        payload[section] = coerced_rows

    return payload


def sanitize_asset_name(raw_name: str) -> tuple[str, bool, str | None]:
    name = raw_name.strip()
    lowered = name.lower()

    if lowered.startswith(TYPE_LABEL_PREFIX):
        return name, True, "asset name came from 'Type:' label"
    if FLOW_LABEL_PATTERN.match(lowered):
        return name, True, "asset name came from data-flow label"
    if lowered.startswith(ASSET_LABEL_PREFIX):
        stripped = name.split(":", maxsplit=1)[1].strip()
        return stripped or name, False, None
    return name, False, None


def _candidate_asset_aliases(name: str, asset_type: str | None) -> set[str]:
    aliases: set[str] = set()
    normalized_name = normalize_for_match(name)

    for key, terms in ASSET_NAME_EVIDENCE_ALIASES.items():
        if normalize_for_match(key) == normalized_name:
            aliases.update(terms)

    inferred_asset_type = canonicalize_asset_type(name)
    if inferred_asset_type is not None:
        aliases.update(ASSET_TYPE_EVIDENCE_ALIASES.get(inferred_asset_type, set()))

    if asset_type is not None:
        aliases.update(ASSET_TYPE_EVIDENCE_ALIASES.get(asset_type, set()))

    return aliases


def _alias_supported_in_source(*, name: str, normalized_source: str, asset_type: str | None) -> bool:
    aliases = _candidate_asset_aliases(name, asset_type)
    for alias in aliases:
        normalized_alias = normalize_for_match(alias)
        if normalized_alias and normalized_alias in normalized_source:
            return True
    return False


def is_supported_asset_name(name: str, normalized_source: str, *, asset_type: str | None = None) -> bool:
    normalized_name = normalize_for_match(name)
    if not normalized_name:
        return False
    if normalized_name in normalized_source:
        return True

    if SYNTHETIC_ASSET_NAME_PATTERN.match(normalized_name):
        return False

    if _alias_supported_in_source(name=name, normalized_source=normalized_source, asset_type=asset_type):
        return True

    informative_tokens = {
        token for token in tokenize(name) if token not in GENERIC_ASSET_NAME_TOKENS and not token.isdigit()
    }
    if not informative_tokens:
        return False
    hit_count = sum(1 for token in informative_tokens if token in normalized_source)
    required = len(informative_tokens) if len(informative_tokens) <= 2 else len(informative_tokens) - 1
    return hit_count >= required


def is_supported_control_label(label: str, normalized_source: str) -> bool:
    canonical_label = canonicalize_control_label(label)
    if canonical_label is None:
        return False

    normalized_label = normalize_for_match(canonical_label)
    if not normalized_label:
        return False
    if normalized_label in normalized_source:
        return True

    alias_terms = CONTROL_EVIDENCE_ALIASES.get(normalized_label, set())
    for alias in alias_terms:
        normalized_alias = normalize_for_match(alias)
        if normalized_alias and normalized_alias in normalized_source:
            return True

    informative_tokens = {token for token in tokenize(canonical_label) if token not in CONTROL_STOP_TOKENS}
    if not informative_tokens:
        return False
    hit_count = sum(1 for token in informative_tokens if token in normalized_source)
    required = len(informative_tokens) if len(informative_tokens) <= 2 else len(informative_tokens) - 1
    return hit_count >= required


def canonicalize_control_label(label: object) -> str | None:
    raw = none_if_empty(label)
    if raw is None:
        return None

    normalized = normalize_for_match(raw)
    mapped = CONTROL_LABEL_NORMALIZATION_MAP.get(normalized, raw)
    cleaned = none_if_empty(mapped)
    return cleaned


def canonicalize_asset_type(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text in CANONICAL_ASSET_TYPES:
        return text
    text_lower = text.lower()
    mapped = CANONICAL_ASSET_TYPE_MAP.get(text_lower)
    if mapped in CANONICAL_ASSET_TYPES:
        return mapped
    return CANONICAL_ASSET_TYPES_BY_LOWER.get(text_lower)


def normalize_criticality(value: object, *, warnings: list[str]) -> str:
    text = str(value or "medium").strip().lower()
    if text not in CRITICALITY_VALUES:
        warnings.append(f"Unknown criticality '{text}' normalized to 'medium'")
        return "medium"
    return text


def normalize_protocol(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip().upper()
    if text in {"TCP", "UDP"}:
        return text
    if text in {"", "NONE", "NULL"}:
        return None
    return None


def normalize_port(value: object, *, warnings: list[str], service_name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, str) and value.strip().lower() in {"", "none", "null"}:
        return None
    try:
        port = int(value)
    except (TypeError, ValueError):
        warnings.append(f"Invalid port '{value}' dropped for service '{service_name}'")
        return None
    if not (1 <= port <= 65535):
        warnings.append(f"Out-of-range port '{port}' dropped for service '{service_name}'")
        return None
    return port


def validate_candidate_zones(
    zones: list[CandidateZone],
    *,
    raw_text: str,
    warnings: list[str],
) -> list[CandidateZone]:
    validated: list[CandidateZone] = []
    seen: set[tuple[str, str]] = set()
    normalized_source = normalize_for_match(raw_text)

    for zone in zones:
        evidence_items = normalize_evidence_items(zone.evidence)
        if not evidence_items:
            warnings.append(f"Dropped zone '{zone.name}' because evidence is missing")
            continue

        if not any(is_evidence_supported(item, normalized_source) for item in evidence_items):
            warnings.append(f"Dropped zone '{zone.name}' because evidence is not supported by source text")
            continue

        name = zone.name.strip()
        if not name:
            warnings.append("Dropped zone with empty name")
            continue

        dedupe_key = (normalize_for_match(name), zone.zone_type)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        validated.append(
            CandidateZone(
                zone_key=slugify(zone.zone_key or name),
                name=name[:255],
                zone_type=zone.zone_type,
                description=none_if_empty(zone.description),
                evidence=evidence_items,
            )
        )

    return validated


def validate_zone_assets(
    *,
    zone: CandidateZone,
    result: ZoneAssetsResult,
    raw_text: str,
    zone_local_text: str,
    warnings: list[str],
) -> dict | None:
    asset_rows: list[dict] = []
    asset_seen: set[tuple[str, str, str | None, str | None, str | None]] = set()
    source_text = normalize_for_match(f"{raw_text}\n{zone_local_text}")

    for asset in result.assets:
        canonical_asset_type = canonicalize_asset_type(asset.asset_type)
        if canonical_asset_type is None:
            warnings.append(f"Dropped unsupported asset type '{asset.asset_type}' in zone '{zone.name}'")
            continue

        evidence_items = normalize_evidence_items(asset.evidence)
        if not evidence_items:
            warnings.append(f"Dropped asset '{asset.name}' in zone '{zone.name}' because evidence is missing")
            continue
        if not any(is_evidence_supported(item, source_text) for item in evidence_items):
            warnings.append(f"Dropped asset '{asset.name}' in zone '{zone.name}' because evidence is unsupported")
            continue

        criticality = normalize_criticality(asset.criticality, warnings=warnings)
        asset_name, force_drop, drop_reason = sanitize_asset_name(asset.name.strip())
        if force_drop:
            warnings.append(f"Dropped asset '{asset.name}' in zone '{zone.name}' because {drop_reason}")
            continue
        if not is_supported_asset_name(asset_name, source_text, asset_type=canonical_asset_type):
            warnings.append(f"Dropped synthetic or unsupported asset name '{asset.name}' in zone '{zone.name}'")
            continue

        dedupe_key = (
            normalize_for_match(asset_name),
            canonical_asset_type,
            none_if_empty(asset.vendor),
            none_if_empty(asset.product),
            none_if_empty(asset.version),
        )
        if dedupe_key in asset_seen:
            continue
        asset_seen.add(dedupe_key)

        services: list[dict] = []
        service_seen: set[tuple[str, str | None, int | None]] = set()
        for service in asset.services:
            service_evidence_items = normalize_evidence_items(service.evidence)
            if not service_evidence_items:
                continue
            if not any(is_evidence_supported(item, source_text) for item in service_evidence_items):
                continue

            protocol = normalize_protocol(service.protocol)
            port = normalize_port(service.port, warnings=warnings, service_name=service.service_name)
            dedupe_service = (service.service_name.strip().lower(), protocol, port)
            if dedupe_service in service_seen:
                continue
            service_seen.add(dedupe_service)

            services.append(
                {
                    "service_name": service.service_name.strip()[:255],
                    "protocol": protocol,
                    "port": port,
                    "is_exposed": bool(service.is_exposed),
                    "evidence": service_evidence_items,
                }
            )

        asset_rows.append(
            {
                "asset_key": slugify(asset.asset_key or asset_name),
                "name": asset_name[:255],
                "asset_type": canonical_asset_type,
                "vendor": none_if_empty(asset.vendor),
                "product": none_if_empty(asset.product),
                "version": none_if_empty(asset.version),
                "criticality": criticality,
                "evidence": evidence_items,
                "services": services,
            }
        )

    return {"zone_key": zone.zone_key, "assets": asset_rows}


def normalize_profile(
    profile_payload: dict,
    *,
    raw_text: str,
) -> tuple[CanonicalArchitectureProfile, list[str]]:
    warnings: list[str] = []
    normalized_source = normalize_for_match(raw_text)

    zones: list[dict] = []
    zone_seen: set[tuple[str, str]] = set()
    zone_id_map: dict[str, str] = {}
    for zone in profile_payload.get("zones", []):
        name = str(zone.get("name") or "").strip()
        if not name:
            warnings.append("Dropped zone with empty name")
            continue

        evidence_items = normalize_evidence_items(zone.get("evidence"))
        if not evidence_items:
            warnings.append(f"Dropped zone '{name}' because evidence is missing")
            continue
        if not any(is_evidence_supported(item, normalized_source) for item in evidence_items):
            warnings.append(f"Dropped zone '{name}' because evidence is unsupported")
            continue

        zone_type = str(zone.get("zone_type") or "").strip().lower()
        if zone_type not in ALLOWED_ZONE_TYPES:
            warnings.append(f"Unknown zone_type '{zone_type}' normalized to 'other'")
            zone_type = "other"

        dedupe_key = (normalize_for_match(name), zone_type)
        if dedupe_key in zone_seen:
            continue
        zone_seen.add(dedupe_key)

        zone_id = f"z{len(zones) + 1}"
        source_id = str(zone.get("id") or zone_id)
        zone_id_map[source_id] = zone_id
        zones.append(
            {
                "id": zone_id,
                "name": name[:255],
                "zone_type": zone_type,
                "description": none_if_empty(zone.get("description")),
                "evidence": [item[:4000] for item in evidence_items],
            }
        )

    assets: list[dict] = []
    asset_seen: set[tuple[str, str, str | None, str | None, str | None]] = set()
    asset_id_map: dict[str, str] = {}
    for asset in profile_payload.get("assets", []):
        source_zone_id = str(asset.get("zone_id") or "")
        normalized_zone_id = zone_id_map.get(source_zone_id)
        if normalized_zone_id is None:
            warnings.append(f"Dropped asset '{asset.get('name', 'unknown')}' because zone reference is missing")
            continue

        asset_type = canonicalize_asset_type(asset.get("asset_type"))
        if asset_type is None:
            warnings.append(f"Dropped unsupported asset_type '{asset.get('asset_type')}'")
            continue

        name = str(asset.get("name") or "").strip()
        if not name:
            warnings.append("Dropped asset with empty name")
            continue
        name, force_drop, drop_reason = sanitize_asset_name(name)
        if force_drop:
            warnings.append(f"Dropped asset '{asset.get('name', 'unknown')}' because {drop_reason}")
            continue
        if not is_supported_asset_name(name, normalized_source, asset_type=asset_type):
            warnings.append(f"Dropped synthetic or unsupported asset name '{asset.get('name', 'unknown')}'")
            continue

        evidence_items = normalize_evidence_items(asset.get("evidence"))
        if not evidence_items:
            warnings.append(f"Dropped asset '{name}' because evidence is missing")
            continue
        if not any(is_evidence_supported(item, normalized_source) for item in evidence_items):
            warnings.append(f"Dropped asset '{name}' because evidence is unsupported")
            continue

        criticality = normalize_criticality(asset.get("criticality"), warnings=warnings)
        vendor = none_if_empty(asset.get("vendor"))
        product = none_if_empty(asset.get("product"))
        version = none_if_empty(asset.get("version"))
        # Cross-zone dedup: same asset name + type is a duplicate even in different zones
        dedupe_key = (normalize_for_match(name), asset_type, vendor, product, version)
        if dedupe_key in asset_seen:
            continue
        asset_seen.add(dedupe_key)

        asset_id = f"a{len(assets) + 1}"
        source_id = str(asset.get("id") or asset_id)
        asset_id_map[source_id] = asset_id
        assets.append(
            {
                "id": asset_id,
                "zone_id": normalized_zone_id,
                "name": name[:255],
                "asset_type": asset_type,
                "vendor": vendor,
                "product": product,
                "version": version,
                "criticality": criticality,
                "evidence": [item[:4000] for item in evidence_items],
            }
        )

    services: list[dict] = []
    service_seen: set[tuple[str, str, str | None, int | None]] = set()
    for service in profile_payload.get("services", []):
        source_asset_id = str(service.get("asset_id") or "")
        normalized_asset_id = asset_id_map.get(source_asset_id)
        if normalized_asset_id is None:
            warnings.append(
                f"Dropped service '{service.get('service_name', 'unknown')}' because asset reference is missing"
            )
            continue

        service_name = str(service.get("service_name") or "").strip()
        if not service_name:
            warnings.append("Dropped service with empty service_name")
            continue

        evidence_items = normalize_evidence_items(service.get("evidence"))
        if not evidence_items:
            warnings.append(f"Dropped service '{service_name}' because evidence is missing")
            continue
        if not any(is_evidence_supported(item, normalized_source) for item in evidence_items):
            warnings.append(f"Dropped service '{service_name}' because evidence is unsupported")
            continue

        protocol = normalize_protocol(service.get("protocol"))
        port = normalize_port(service.get("port"), warnings=warnings, service_name=service_name)
        dedupe_key = (normalized_asset_id, service_name.lower(), protocol, port)
        if dedupe_key in service_seen:
            continue
        service_seen.add(dedupe_key)

        services.append(
            {
                "id": f"s{len(services) + 1}",
                "asset_id": normalized_asset_id,
                "service_name": service_name[:255],
                "protocol": protocol,
                "port": port,
                "is_exposed": bool(service.get("is_exposed", False)),
                "evidence": [item[:4000] for item in evidence_items],
            }
        )

    raw_security_controls = normalize_string_list(profile_payload.get("security_controls", []))
    canonical_controls = [canonicalize_control_label(label) for label in raw_security_controls]
    canonical_controls = sorted({label for label in canonical_controls if label})
    supported_security_controls = [
        label for label in canonical_controls if is_supported_control_label(label, normalized_source)
    ]
    dropped_controls = [label for label in canonical_controls if label not in supported_security_controls]

    profile = CanonicalArchitectureProfile(
        organization_name=none_if_empty(profile_payload.get("organization_name")),
        architecture_summary=none_if_empty(profile_payload.get("architecture_summary")),
        technologies=normalize_string_list(profile_payload.get("technologies", [])),
        security_controls=supported_security_controls,
        network_segmentation_notes=none_if_empty(profile_payload.get("network_segmentation_notes")),
        zones=zones,
        assets=assets,
        services=services,
    )
    for label in dropped_controls:
        warnings.append(f"Dropped over-inferred security control '{label}'")

    return profile, warnings


def validate_normalized_profile(profile_payload: dict, *, raw_text: str) -> tuple[dict | None, list[str]]:
    coerced_payload = coerce_canonical_profile_evidence_lists(profile_payload)
    try:
        profile, warnings = normalize_profile(coerced_payload, raw_text=raw_text)
    except ValidationError as exc:
        return None, [f"Final canonical profile validation failed: {exc.errors()[0]['msg']}"]
    return profile.model_dump(), warnings
