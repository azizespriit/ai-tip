"""Constants for staged Qwen extraction internals."""

from __future__ import annotations

DEFAULT_QWEN_EXTRACTION_MODEL = "qwen3:4b-instruct"

STAGE_EXTRACT_CANDIDATE_ZONES = "extract_candidate_zones"
STAGE_CLASSIFY_AND_ZONES = "classify_and_extract_zones"
STAGE_EXTRACT_ZONE_ASSETS = "extract_zone_assets"
STAGE_NORMALIZE_PROFILE = "normalize_profile"

PROMPT_FILES = {
    "classify": "classify the document.Txt",
    "zones": "extract candidate zones.txt",
    "classify_and_zones": "classify_and_extract_zones.txt",
    "zone_assets": "Extract assets and services for one zone.txt",
    "normalize": "final canonical normalization.txt",
}

STAGE_RETRY_BUDGET = {
    "classify": 2,
    "zones": 2,
    "classify_and_zones": 2,
    "zone_assets": 2,
    "normalize": 1,
}

MAX_GLOBAL_CONTEXT_CHARS = 16_000
MAX_SHORT_CONTEXT_CHARS = 3_500
MAX_ZONE_CONTEXT_WORDS = 1_600
MAX_ZONE_CONTEXT_CHARS = 9_000

INFRA_CUE_TERMS = {
    "server",
    "database",
    "firewall",
    "waf",
    "gateway",
    "cache",
    "queue",
    "storage",
    "kubernetes",
    "container",
    "iam",
    "service",
    "port",
    "protocol",
    "vpn",
    "proxy",
    "load balancer",
    "identity",
    "idp",
    "sso",
    "oauth",
    "oidc",
    "secrets",
    "secret",
    "vault",
    "key vault",
    "kms",
    "key management",
    "certificate",
    "rbac",
}

CANONICAL_ASSET_TYPES = {
    "server",
    "firewall",
    "WAF",
    "SIEM",
    "endpoint",
    "web_app",
    "api_gateway",
    "database",
    "cache",
    "message_queue",
    "object_storage",
    "container_platform",
    "VPN",
    "AD",
    "IAM",
    "IDS_IPS",
    "proxy",
    "LB",
    "bastion",
    "mail_gateway",
}
CANONICAL_ASSET_TYPES_BY_LOWER = {item.lower(): item for item in CANONICAL_ASSET_TYPES}

CRITICALITY_VALUES = {"critical", "high", "medium", "low"}

PROMPT_REPAIR_SUFFIX = "Return strict JSON only, matching schema exactly."
