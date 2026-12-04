"""Constants for the scoring slice."""

from __future__ import annotations

SLICE_NAME = "scoring"

# Cache
SCORE_CACHE_KEY_PREFIX = "cache:scores"
SCORABLE_ARTICLE_STATUSES = ("enriched", "embedded")

# Relevance component max points
RELEVANCE_PRODUCT_MATCH_MAX = 25.0
RELEVANCE_SERVICE_MATCH_MAX = 15.0
RELEVANCE_ZONE_MATCH_MAX = 15.0
RELEVANCE_ATTACK_TTP_MATCH_MAX = 10.0
RELEVANCE_SEMANTIC_SIMILARITY_MAX = 15.0
RELEVANCE_CRITICAL_ASSET_MATCH_MAX = 20.0

# Risk component max points
RISK_KEV_LISTED_MAX = 25.0
RISK_EPSS_HIGH_MAX = 20.0
RISK_SOURCE_TRUST_MAX = 15.0
RISK_ACTIVE_EXPLOITATION_MAX = 15.0
RISK_IOC_RICHNESS_MAX = 10.0
RISK_ASSET_CRITICALITY_MAX = 15.0

# Severity thresholds
SEVERITY_LOW_MAX = 39.0
SEVERITY_MEDIUM_MAX = 69.0
SEVERITY_HIGH_MAX = 84.0

# Match confidence map (priority ordered)
MATCH_CONFIDENCE_BY_TYPE = {
    "cpe": 1.0,
    "product": 0.8,
    "service": 0.6,
    "vendor": 0.5,
    "technology": 0.3,  # keyword fallback mapped to DB-allowed type
}

MATCH_PRIORITY = ("cpe", "product", "service", "vendor", "technology")

PRODUCT_MATCH_POINTS = {
    "cpe": 25.0,
    "product": 15.0,
    "vendor": 10.0,
}

EPSS_SCORE_BUCKETS = (
    (0.5, 20.0),
    (0.3, 15.0),
    (0.1, 10.0),
    (0.0, 5.0),
)

IOC_RICHNESS_BUCKETS = (
    (5, 10.0),
    (3, 7.0),
    (1, 4.0),
    (0, 0.0),
)

ACTIVE_EXPLOITATION_PATTERNS = (
    "active exploitation",
    "exploited in the wild",
    "in the wild",
    "under active attack",
    "being exploited",
    "exploitation observed",
    "mass exploitation",
    "weaponized exploit",
    "zero-day exploited",
    "confirmed exploitation",
)

SOURCE_TRUST_POINTS = {
    "high": 15.0,
    "medium": 10.0,
    "low": 5.0,
}

ASSET_CRITICALITY_RELEVANCE_WEIGHT = {
    "critical": 1.0,
    "high": 0.75,
    "medium": 0.5,
    "low": 0.25,
}

ASSET_CRITICALITY_RISK_POINTS = {
    "critical": 15.0,
    "high": 12.0,
    "medium": 8.0,
    "low": 4.0,
}
