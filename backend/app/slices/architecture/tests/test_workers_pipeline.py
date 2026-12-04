from app.slices.architecture.services.context_slicer import slice_zone_local_context
from app.slices.architecture.services.extraction_constants import MAX_ZONE_CONTEXT_CHARS
from app.slices.architecture.services.extraction_models import CandidateZone, CandidateZoneResult, ZoneAssetsResult
from app.slices.architecture.services.llm_json import parse_json_object
from app.slices.architecture.services.normalization import (
    canonicalize_asset_type,
    normalize_profile,
    validate_normalized_profile,
    validate_zone_assets,
)


def test_parse_json_object_recovers_fenced_payload() -> None:
    payload = """```json
{
  "document_type": "structured",
  "confidence": 0.9,
  "signals": ["table rows"]
}
```"""

    parsed = parse_json_object(payload)

    assert isinstance(parsed, dict)
    assert parsed["document_type"] == "structured"
    assert parsed["confidence"] == 0.9


def test_parse_json_object_repairs_trailing_comma_and_unclosed_brace() -> None:
    payload = '{"zones":[{"zone_key":"dmz","name":"DMZ","zone_type":"dmz","evidence":["DMZ segment"],}],'

    parsed = parse_json_object(payload)

    assert isinstance(parsed, dict)
    assert parsed["zones"][0]["zone_key"] == "dmz"


def test_candidate_zone_result_accepts_string_evidence() -> None:
    payload = {
        "zones": [
            {
                "zone_key": "internet_edge",
                "name": "Internet Edge",
                "zone_type": "dmz",
                "description": "Perimeter zone",
                "evidence": "Internet-facing services are isolated in a hardened DMZ",
            }
        ]
    }

    result = CandidateZoneResult.model_validate(payload)

    assert len(result.zones) == 1
    assert result.zones[0].evidence == ["Internet-facing services are isolated in a hardened DMZ"]


def test_canonicalize_asset_type_expanded_taxonomy_mappings() -> None:
    assert canonicalize_asset_type("redis") == "cache"
    assert canonicalize_asset_type("API Gateway") == "api_gateway"
    assert canonicalize_asset_type("identity provider") == "IAM"
    assert canonicalize_asset_type("identity-provider") == "IAM"
    assert canonicalize_asset_type("secrets-manager") == "IAM"
    assert canonicalize_asset_type("key vault") == "IAM"
    assert canonicalize_asset_type("ddos-protection") == "WAF"
    assert canonicalize_asset_type("queue-worker") == "server"
    assert canonicalize_asset_type("web application firewall") == "WAF"
    assert canonicalize_asset_type("jump host") == "bastion"


def test_slice_zone_local_context_caps_and_focuses() -> None:
    raw_text = (
        "Internal zone hosts the application servers and database services. " * 80
        + "\n\n"
        + "DMZ zone contains reverse proxy and firewall rules for internet traffic. " * 80
    )
    zone = CandidateZone(
        zone_key="dmz",
        name="DMZ",
        zone_type="dmz",
        description="Perimeter zone",
        evidence=["DMZ zone contains reverse proxy"],
    )

    local_context, warnings = slice_zone_local_context(raw_text, zone)

    assert "DMZ zone contains reverse proxy" in local_context
    assert len(local_context) <= MAX_ZONE_CONTEXT_CHARS
    assert warnings == []


def test_normalize_profile_drops_unsupported_and_invalid_references() -> None:
    raw_text = (
        "DMZ zone separates internet traffic. "
        "Web gateway in DMZ exposes HTTPS. "
        "Firewall protects DMZ perimeter. "
        "Internal zone hosts database servers."
    )
    payload = {
        "organization_name": "Acme",
        "architecture_summary": "Two-zone topology",
        "technologies": ["Nginx", "PostgreSQL", "Nginx"],
        "security_controls": ["Firewall", "Firewall", "Zero Trust Architecture"],
        "network_segmentation_notes": "DMZ and Internal",
        "zones": [
            {
                "id": "zsrc1",
                "name": "DMZ",
                "zone_type": "dmz",
                "description": "Perimeter",
                "evidence": "DMZ zone separates internet traffic",
            },
            {
                "id": "zsrc2",
                "name": "Unknown",
                "zone_type": "other",
                "description": None,
                "evidence": "not in source",
            },
        ],
        "assets": [
            {
                "id": "asrc1",
                "zone_id": "zsrc1",
                "name": "Web Gateway",
                "asset_type": "proxy",
                "vendor": None,
                "product": None,
                "version": None,
                "criticality": "high",
                "evidence": "Web gateway in DMZ exposes HTTPS",
            },
            {
                "id": "asrc2",
                "zone_id": "zmissing",
                "name": "Orphan",
                "asset_type": "server",
                "vendor": None,
                "product": None,
                "version": None,
                "criticality": "medium",
                "evidence": "Internal zone hosts database servers",
            },
            {
                "id": "asrc3",
                "zone_id": "zsrc1",
                "name": "BadType",
                "asset_type": "router",
                "vendor": None,
                "product": None,
                "version": None,
                "criticality": "low",
                "evidence": "Web gateway in DMZ exposes HTTPS",
            },
            {
                "id": "asrc4",
                "zone_id": "zsrc1",
                "name": "siem-01",
                "asset_type": "SIEM",
                "vendor": None,
                "product": None,
                "version": None,
                "criticality": "low",
                "evidence": "DMZ zone separates internet traffic",
            },
        ],
        "services": [
            {
                "id": "ssrc1",
                "asset_id": "asrc1",
                "service_name": "HTTPS",
                "protocol": "TCP",
                "port": 443,
                "is_exposed": True,
                "evidence": "exposes HTTPS",
            },
            {
                "id": "ssrc2",
                "asset_id": "asrc2",
                "service_name": "SSH",
                "protocol": "TCP",
                "port": 22,
                "is_exposed": False,
                "evidence": "ssh access",
            },
        ],
    }

    profile, warnings = normalize_profile(payload, raw_text=raw_text)

    assert len(profile.zones) == 1
    assert len(profile.assets) == 1
    assert len(profile.services) == 1
    assert profile.zones[0].id == "z1"
    assert profile.assets[0].zone_id == "z1"
    assert profile.services[0].asset_id == "a1"
    assert profile.technologies == ["Nginx", "PostgreSQL"]
    assert profile.security_controls == ["Firewall"]
    assert any("unsupported asset_type" in warning for warning in warnings)
    assert any("synthetic or unsupported asset name" in warning for warning in warnings)
    assert any("Dropped over-inferred security control 'Zero Trust Architecture'" in warning for warning in warnings)


def test_validate_normalized_profile_coerces_string_evidence_to_list() -> None:
    raw_text = (
        "DMZ zone separates internet traffic. "
        "Web gateway in DMZ exposes HTTPS. "
        "Firewall protects DMZ perimeter."
    )
    payload = {
        "organization_name": "Acme",
        "architecture_summary": "Simple topology",
        "technologies": ["Nginx"],
        "security_controls": ["Firewall"],
        "network_segmentation_notes": "DMZ",
        "zones": [
            {
                "id": "z1",
                "name": "DMZ",
                "zone_type": "dmz",
                "description": None,
                "evidence": "DMZ zone separates internet traffic",
            }
        ],
        "assets": [
            {
                "id": "a1",
                "zone_id": "z1",
                "name": "Web Gateway",
                "asset_type": "proxy",
                "vendor": None,
                "product": None,
                "version": None,
                "criticality": "high",
                "evidence": "Web gateway in DMZ exposes HTTPS",
            }
        ],
        "services": [
            {
                "id": "s1",
                "asset_id": "a1",
                "service_name": "HTTPS",
                "protocol": "TCP",
                "port": 443,
                "is_exposed": True,
                "evidence": "Web gateway in DMZ exposes HTTPS",
            }
        ],
    }

    normalized, warnings = validate_normalized_profile(payload, raw_text=raw_text)

    assert normalized is not None
    assert warnings == []
    assert normalized["zones"][0]["evidence"] == ["DMZ zone separates internet traffic"]
    assert normalized["assets"][0]["evidence"] == ["Web gateway in DMZ exposes HTTPS"]
    assert normalized["services"][0]["evidence"] == ["Web gateway in DMZ exposes HTTPS"]


def test_normalize_profile_maps_rbac_to_access_control_when_supported() -> None:
    raw_text = (
        "The system enforces access controls across all zones. "
        "Least privilege access is required for sensitive resources."
    )
    payload = {
        "organization_name": "Acme",
        "architecture_summary": None,
        "technologies": [],
        "security_controls": ["role-based access control", "rbac", "least privilege"],
        "network_segmentation_notes": None,
        "zones": [],
        "assets": [],
        "services": [],
    }

    profile, warnings = normalize_profile(payload, raw_text=raw_text)

    assert profile.security_controls == ["access control", "least privilege access"]
    assert not any("role-based access control" in warning for warning in warnings)


def test_validate_zone_assets_keeps_secrets_manager_when_supported_by_vault_context() -> None:
    raw_text = (
        "Management zone centralizes identity controls and stores credentials in Azure Key Vault. "
        "Secrets are rotated and accessed through IAM policies."
    )
    zone = CandidateZone(
        zone_key="management",
        name="Management",
        zone_type="other",
        description="Identity and secret management",
        evidence=["Management zone centralizes identity controls"],
    )
    result = ZoneAssetsResult.model_validate(
        {
            "zone_key": "management",
            "assets": [
                {
                    "asset_key": "secrets_manager",
                    "name": "secrets manager",
                    "asset_type": "IAM",
                    "vendor": "Microsoft",
                    "product": "Azure Key Vault",
                    "version": None,
                    "criticality": "high",
                    "evidence": ["credentials in Azure Key Vault"],
                    "services": [],
                }
            ],
        }
    )

    warnings: list[str] = []
    payload = validate_zone_assets(
        zone=zone,
        result=result,
        raw_text=raw_text,
        zone_local_text=raw_text,
        warnings=warnings,
    )

    assert payload is not None
    assert len(payload["assets"]) == 1
    assert payload["assets"][0]["name"] == "secrets manager"
    assert payload["assets"][0]["asset_type"] == "IAM"
    assert not any("synthetic or unsupported asset name" in warning for warning in warnings)


def test_normalize_profile_keeps_secrets_manager_when_context_uses_vault_synonym() -> None:
    raw_text = (
        "The Management zone uses Azure Key Vault for secret storage and key management. "
        "IAM policies enforce access controls for applications and operators."
    )
    payload = {
        "organization_name": "Acme",
        "architecture_summary": "Management security services",
        "technologies": ["Azure Key Vault"],
        "security_controls": ["access control"],
        "network_segmentation_notes": "Management zone separated from internal workloads",
        "zones": [
            {
                "id": "zsrc1",
                "name": "Management",
                "zone_type": "other",
                "description": "Identity and secrets controls",
                "evidence": "Management zone uses Azure Key Vault",
            }
        ],
        "assets": [
            {
                "id": "asrc1",
                "zone_id": "zsrc1",
                "name": "secrets manager",
                "asset_type": "IAM",
                "vendor": "Microsoft",
                "product": "Azure Key Vault",
                "version": None,
                "criticality": "high",
                "evidence": "Azure Key Vault for secret storage and key management",
            }
        ],
        "services": [],
    }

    profile, warnings = normalize_profile(payload, raw_text=raw_text)

    assert len(profile.assets) == 1
    assert profile.assets[0].name == "secrets manager"
    assert profile.assets[0].asset_type == "IAM"
    assert not any("synthetic or unsupported asset name 'secrets manager'" in warning for warning in warnings)
