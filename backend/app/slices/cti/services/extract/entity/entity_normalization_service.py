"""Entity normalisation and EntityType mapping."""

from __future__ import annotations

import re

from app.slices.cti.enums import EntityType

_NER_LABEL_TO_ENTITY_TYPE: dict[str, EntityType] = {
    # SecureBERT-style labels
    "THREAT_ACTOR": EntityType.THREAT_ACTOR,
    "ACTOR": EntityType.THREAT_ACTOR,
    "APT": EntityType.THREAT_ACTOR,
    "MALWARE": EntityType.MALWARE,
    "MAL": EntityType.MALWARE,
    "TOOL": EntityType.TOOL,
    "VULNERABILITY": EntityType.VULNERABILITY,
    "CVE": EntityType.VULNERABILITY,
    "CAMPAIGN": EntityType.CAMPAIGN,
    "INTRUSION_SET": EntityType.INTRUSION_SET,
    "IDENTITY": EntityType.IDENTITY,
    "INFRASTRUCTURE": EntityType.INFRASTRUCTURE,
    # Generic NER labels that may appear
    "ORG": EntityType.IDENTITY,
    "ORGANIZATION": EntityType.IDENTITY,
    "MISC": EntityType.TOOL,
}

# Common English stopwords and noise tokens that NER models sometimes tag
_STOPWORDS: frozenset[str] = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "are", "was",
    "were", "been", "have", "has", "had", "not", "but", "its", "can",
    "will", "all", "any", "more", "also", "than", "new", "one", "two",
    "use", "used", "may", "said", "who", "how", "which", "each",
    "other", "some", "such", "into", "over", "after", "only",
    "our", "your", "http", "https", "www", "com", "org", "net",
    # Generic nouns the NER model frequently misclassifies as entities
    "members", "employees", "developers", "maintainers", "users",
    "lead", "date", "versions", "data", "companys", "company",
    "individual", "individuals", "team", "group", "firms",
    "researchers", "analysts", "victims", "attackers", "hackers",
    "however", "further", "also", "according", "report", "reports",
    "access", "information", "system", "systems", "network", "networks",
    "security", "services", "service", "update", "updates",
})

_MIN_ENTITY_LENGTH = 3

# Punctuation to strip from entity boundaries
_BOUNDARY_PUNCT = re.compile(r'^[\s,.:;!?()"\'#*\[\]{}]+|[\s,.:;!?()"\'#*\[\]{}]+$')

# Sentence-break pattern inside an entity value (period + space + uppercase or quote)
_SENTENCE_BREAK = re.compile(r'\.\s+[A-Z"\']')

# Possessive suffixes
_POSSESSIVE_RE = re.compile(r"['\u2019]s?$")

# Markdown / formatting artifacts
_MARKDOWN_ARTIFACTS = re.compile(r'#{2,}')

# Parenthetical version fragments: e.g. "0.30.4)" or "v2.1.0"
_VERSION_FRAGMENT = re.compile(r'^[\d.v]+[)]?$', re.IGNORECASE)


class EntityNormalizationService:
    """Maps NER entity_group labels to ``EntityType`` and normalises values."""

    def map_entity_type(self, ner_label: str) -> EntityType | None:
        return _NER_LABEL_TO_ENTITY_TYPE.get(ner_label.upper().strip())

    def normalize_value(self, value: str) -> str:
        """Clean and normalise a raw NER entity value.

        Steps:
        1. Truncate at sentence break (keeps first segment).
        2. Strip trailing possessive forms.
        3. Strip boundary punctuation.
        4. Remove markdown artifacts.
        5. Collapse whitespace.
        """
        v = value

        # 1. Truncate at sentence break (e.g. "Google. Further," → "Google")
        m = _SENTENCE_BREAK.search(v)
        if m:
            v = v[: m.start()]

        # 2. Strip possessives: LinkedIn's → LinkedIn, LinkedIn' → LinkedIn
        v = _POSSESSIVE_RE.sub("", v)

        # 3. Strip boundary punctuation
        v = _BOUNDARY_PUNCT.sub("", v)

        # 4. Remove markdown artifacts
        v = _MARKDOWN_ARTIFACTS.sub("", v)

        # 5. Collapse whitespace
        return " ".join(v.split()).strip()

    def is_noise(self, normalized_value: str) -> bool:
        """Return True if the entity is likely noise (stopword / too short)."""
        val = normalized_value.strip().lower()
        if len(val) < _MIN_ENTITY_LENGTH:
            return True
        if val in _STOPWORDS:
            return True
        # Reject bare version numbers: "0.30.4", "v2.1"
        if _VERSION_FRAGMENT.match(val):
            return True
        return False
