"""Strict topic policy with deterministic refusal gates for chatbot guardrails.

Default posture: REFUSE. A query must pass ALL gates to reach the RAG pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import re

from app.slices.chatbot.constants import REFUSAL_MESSAGES, RefusalCode, ReasoningMode
from app.slices.chatbot.prompts.greetings import (
    BYE_RESPONSE,
    GREETING_NO_ARCHITECTURE,
    GREETING_WITH_ARCHITECTURE,
    THANKS_RESPONSE,
)


class TopicClassification(StrEnum):
    GREETING = "greeting"
    IN_SCOPE = "in_scope"
    REFUSE = "refuse"


# Keep old enums for backward compat during transition
class IntentType(StrEnum):
    GREETING = "greeting"
    ARCHITECTURE = "architecture"
    OFF_TOPIC = "off_topic"


class IntentAction(StrEnum):
    STATIC_REPLY = "static_reply"
    PROCEED_RAG = "proceed_rag"
    REFUSE = "refuse"


@dataclass(slots=True)
class IntentDecision:
    intent: IntentType
    confidence: float
    reason: str
    action: IntentAction


@dataclass(slots=True)
class TopicDecision:
    """Strict topic decision with typed refusal codes and reasoning mode."""
    classification: TopicClassification
    refusal_code: str | None
    reasoning_mode: ReasoningMode
    confidence: float
    reason: str

    @property
    def is_refused(self) -> bool:
        return self.classification == TopicClassification.REFUSE

    @property
    def is_greeting(self) -> bool:
        return self.classification == TopicClassification.GREETING

    @property
    def refusal_message(self) -> str:
        if self.refusal_code:
            return REFUSAL_MESSAGES.get(self.refusal_code, REFUSAL_MESSAGES[RefusalCode.NOT_DOCUMENT_RELATED])
        return ""


_GREETING_PATTERNS = (
    r"\bhello\b",
    r"\bhi\b",
    r"\bhey\b",
    r"\bgood\s+morning\b",
    r"\bgood\s+afternoon\b",
    r"\bgood\s+evening\b",
    r"\bwho\s+are\s+you\b",
    r"\bcan\s+you\s+help\s+me\b",
    r"\bthanks\b",
    r"\bthank\s+you\b",
    r"\bbye\b",
    r"\bgoodbye\b",
)

# Cybersecurity domain terms — any match indicates cyber relevance.
_CYBER_TERMS = frozenset({
    "firewall", "dmz", "ids", "ips", "siem", "vpn", "waf", "nac",
    "malware", "ransomware", "phishing", "exploit", "vulnerability",
    "cve", "patch", "zero-day", "zeroday", "botnet", "rootkit",
    "trojan", "backdoor", "ddos", "dos", "intrusion", "breach",
    "incident", "threat", "attack", "payload", "shellcode",
    "privilege", "escalation", "lateral", "exfiltration",
    "encrypt", "encryption", "decrypt", "cipher", "tls", "ssl", "certificate",
    "authentication", "authorization", "mfa", "sso", "oauth", "saml",
    "ldap", "kerberos", "radius", "acl", "rbac", "zero-trust",
    "pentest", "penetration", "reconnaissance", "scan", "nmap",
    "wireshark", "burp", "metasploit", "cobalt",
    "soc", "noc", "ciso", "ioc", "mitre", "att&ck", "attack",
    "endpoint", "edr", "xdr", "antivirus", "sandbox", "quarantine",
    "whitelist", "blocklist", "allowlist", "blacklist",
    "honeypot", "honeynet", "deception",
    "security", "cybersecurity", "infosec",
    "compliance", "audit", "hardening", "baseline",
    "risk", "scoring", "severity", "critical", "cvss", "epss",
    "remediation", "mitigation", "countermeasure",
    "logging", "monitoring", "alerting", "detection", "prevention",
    "forensic", "artifact", "evidence", "chain-of-custody",
    # Protocol and access terms
    "credential", "password", "protocol", "access", "hash",
    "dns", "http", "https", "ssh", "rdp", "ftp", "snmp",
    "api", "internet", "port",
})

# Architecture / infrastructure document terms.
_DOCUMENT_TERMS = frozenset({
    "architecture", "diagram", "network", "segment", "zone",
    "asset", "server", "host", "port", "service", "database",
    "topology", "infrastructure", "deploy", "configuration",
    "component", "flow", "traffic", "ingress", "egress",
    "subnet", "vlan", "gateway", "router", "switch", "proxy",
    "load-balancer", "loadbalancer", "reverse-proxy", "reverseproxy",
    "bastion", "jumpbox", "perimeter", "internal", "external",
    "cloud", "on-premise", "onpremise", "hybrid",
    "wan", "lan", "dmz", "tier", "layer",
    "container", "docker", "kubernetes", "virtual", "hypervisor",
    "failover", "redundancy", "backup", "disaster-recovery",
    "inventory", "catalog", "workload", "application",
    "criticality", "exposure", "classify", "category",
    "document", "uploaded", "file", "pdf",
    # Infrastructure and connectivity terms
    "internet", "intranet", "protocol", "interface", "connection",
    "rule", "policy", "domain", "device", "client",
    "expose", "exposed", "public", "private",
    "api", "resource", "credential", "permission", "access",
    "configure", "route", "address", "web", "mail",
    "role", "group", "sensitive", "dns",
})

# Speculative language patterns.
_SPECULATIVE_PATTERNS = (
    r"\bwhat\s+if\b",
    r"\bcould\s+it\s+be\b",
    r"\bwould\s+happen\s+if\b",
    r"\bwhat\s+would\b",
    r"\bimagine\b",
    r"\bhypothetical\b",
    r"\bpredict\b",
    r"\bforecast\b",
    r"\bspeculat\w*\b",
    r"\bwhat\s+might\b",
    r"\bin\s+theory\b",
    r"\blet\s*['\u2019]?s\s+say\b",
    r"\bassume\s+that\b",
)

# Off-topic terms that have nothing to do with cybersecurity.
_OFF_TOPIC_TERMS = frozenset({
    "election", "football", "soccer", "basketball", "movie", "film",
    "recipe", "cooking", "astrology", "horoscope", "celebrity",
    "lottery", "travel", "vacation", "holiday", "weather",
    "stock", "crypto", "bitcoin", "fashion", "music", "song",
    "game", "gaming", "sport", "dating", "relationship",
})

# Common English stop words that don't count as content words.
_STOP_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "shall",
    "should", "may", "might", "must", "can", "could",
    "i", "me", "my", "you", "your", "we", "our", "they", "them",
    "he", "she", "it", "its", "his", "her", "if", "of", "in", "on",
    "at", "to", "for", "with", "by", "from", "up", "about", "into",
    "through", "during", "before", "after", "above", "below", "between",
    "out", "off", "over", "under", "and", "but", "or", "nor", "not",
    "so", "yet", "both", "either", "neither", "each", "every",
    "all", "any", "few", "more", "most", "other", "some", "such",
    "no", "only", "same", "than", "too", "very", "just", "because",
    "as", "until", "while", "that", "which", "who", "whom", "this",
    "these", "those", "what", "how", "where", "when", "why",
    "there", "here", "then", "now", "also", "still", "already",
})

# Relational reasoning indicators.
_RELATIONAL_PATTERNS = (
    r"\brelationship\b",
    r"\bbetween\b",
    r"\bcompare\b",
    r"\bconnect\w*\b",
    r"\binteract\w*\b",
    r"\bdepend\w*\b",
    r"\baffect\w*\b",
    r"\bimpact\w*\b",
    r"\bcommunicat\w*\b",
    r"\bflow\s+between\b",
    r"\bhow\s+does\b.*\baffect\b",
)

# Ultrathink indicators.
_ULTRATHINK_PATTERNS = (
    r"\banalyze\s+deeply\b",
    r"\bcomprehensive\b",
    r"\bcross[- ]?reference\b",
    r"\bthorough\b",
    r"\bin[- ]?depth\b",
    r"\bdetailed\s+analysis\b",
    r"\bmulti[- ]?factor\b",
    r"\ball\s+(?:zones?|assets?|services?)\b",
    r"\bentire\s+architecture\b",
)


class TopicPolicyService:
    """Strict topic policy — default posture is REFUSE."""

    def classify_strict(self, *, message: str) -> TopicDecision:
        """Run all gates sequentially. First failing gate wins."""
        normalized = self._normalize(message)
        if not normalized:
            return TopicDecision(
                classification=TopicClassification.REFUSE,
                refusal_code=RefusalCode.TOO_GENERIC,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=1.0,
                reason="empty_message",
            )

        # Gate 0: Greeting detection.
        if self._is_greeting(normalized):
            return TopicDecision(
                classification=TopicClassification.GREETING,
                refusal_code=None,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=0.99,
                reason="greeting_or_nicety",
            )

        tokens = normalized.split()
        token_set = set(tokens)
        # Build a stemmed variant set for fuzzy term matching.
        stemmed_set = set()
        for t in token_set:
            stemmed_set.update(self._stem_candidates(t))
        expanded_set = token_set | stemmed_set

        # Gate 1: Off-topic check (highest priority refusal).
        off_topic_hits = len(expanded_set.intersection(_OFF_TOPIC_TERMS))
        cyber_hits = self._count_term_hits(token_set, _CYBER_TERMS)
        doc_hits = self._count_term_hits(token_set, _DOCUMENT_TERMS)

        if off_topic_hits >= 1 and cyber_hits == 0 and doc_hits == 0:
            return TopicDecision(
                classification=TopicClassification.REFUSE,
                refusal_code=RefusalCode.NOT_CYBER,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=min(0.95, 0.7 + off_topic_hits * 0.1),
                reason="off_topic_terms_detected",
            )

        # Gate 2: Cybersecurity domain gate — need at least one cyber OR document term.
        if cyber_hits == 0 and doc_hits == 0:
            return TopicDecision(
                classification=TopicClassification.REFUSE,
                refusal_code=RefusalCode.NOT_CYBER,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=0.85,
                reason="no_cyber_or_doc_terms",
            )

        # Gate 3: Document-relevance gate — need at least one document/architecture term.
        # Pure cyber questions without architecture context are refused.
        if doc_hits == 0 and cyber_hits >= 1:
            # Allow if the query has enough cyber+arch combined signal
            arch_implicit = self._count_prefix_hits(tokens, {
                "architectur", "zone", "asset", "server", "network", "segment",
                "subnet", "topolog", "infrastr", "componen", "deploy", "configur",
                "diagram", "document", "upload", "file",
                "internet", "intranet", "protocol", "interfac", "connect",
                "rule", "polic", "domain", "devic", "client", "expos",
                "public", "privat", "resourc", "credenti", "permiss",
                "address", "route", "api",
            })
            if arch_implicit == 0:
                return TopicDecision(
                    classification=TopicClassification.REFUSE,
                    refusal_code=RefusalCode.NOT_DOCUMENT_RELATED,
                    reasoning_mode=ReasoningMode.SIMPLE,
                    confidence=0.75,
                    reason="cyber_but_not_document_related",
                )

        # Gate 4: Too-generic detection.
        # A query needs enough substance to drive good retrieval.
        # Short natural-language questions (4+ total tokens) with at least
        # one domain term are accepted; truly vague fragments are refused.
        content_words = [t for t in tokens if t not in _STOP_WORDS and len(t) > 2]
        if len(content_words) < 2 and len(tokens) < 4:
            return TopicDecision(
                classification=TopicClassification.REFUSE,
                refusal_code=RefusalCode.TOO_GENERIC,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=0.80,
                reason="insufficient_content_words",
            )

        # Gate 5: Speculative detection.
        if self._matches_any(normalized, _SPECULATIVE_PATTERNS):
            return TopicDecision(
                classification=TopicClassification.REFUSE,
                refusal_code=RefusalCode.SPECULATIVE,
                reasoning_mode=ReasoningMode.SIMPLE,
                confidence=0.85,
                reason="speculative_language_detected",
            )

        # All gates passed — classify reasoning mode.
        reasoning_mode = self._classify_reasoning_mode(normalized)
        confidence = min(0.99, 0.6 + (cyber_hits + doc_hits) * 0.06)

        return TopicDecision(
            classification=TopicClassification.IN_SCOPE,
            refusal_code=None,
            reasoning_mode=reasoning_mode,
            confidence=confidence,
            reason="all_gates_passed",
        )

    def classify(self, *, message: str) -> IntentDecision:
        """Backward-compatible wrapper that delegates to strict classification."""
        decision = self.classify_strict(message=message)
        if decision.is_greeting:
            return IntentDecision(
                intent=IntentType.GREETING,
                confidence=decision.confidence,
                reason=decision.reason,
                action=IntentAction.STATIC_REPLY,
            )
        if decision.is_refused:
            return IntentDecision(
                intent=IntentType.OFF_TOPIC,
                confidence=decision.confidence,
                reason=decision.reason,
                action=IntentAction.REFUSE,
            )
        return IntentDecision(
            intent=IntentType.ARCHITECTURE,
            confidence=decision.confidence,
            reason=decision.reason,
            action=IntentAction.PROCEED_RAG,
        )

    def greeting_response(self, *, message: str, has_architecture: bool) -> str:
        normalized = self._normalize(message)
        if "thank" in normalized:
            return THANKS_RESPONSE
        if "bye" in normalized or "goodbye" in normalized:
            return BYE_RESPONSE
        if has_architecture:
            return GREETING_WITH_ARCHITECTURE
        return GREETING_NO_ARCHITECTURE

    @staticmethod
    def off_topic_response() -> str:
        return REFUSAL_MESSAGES[RefusalCode.NOT_DOCUMENT_RELATED]

    @staticmethod
    def _is_greeting(message: str) -> bool:
        return any(re.search(pattern, message) for pattern in _GREETING_PATTERNS)

    @staticmethod
    def _count_term_hits(token_set: set[str], terms: frozenset[str]) -> int:
        # Direct match first.
        count = len(token_set.intersection(terms))
        # Generate candidate stems for unmatched tokens and recheck.
        unmatched = token_set - terms
        for token in unmatched:
            for candidate in TopicPolicyService._stem_candidates(token):
                if candidate in terms:
                    count += 1
                    break
        return count

    @staticmethod
    def _count_prefix_hits(tokens: list[str], prefixes: set[str]) -> int:
        count = 0
        seen: set[str] = set()
        for token in tokens:
            if token in seen:
                continue
            for prefix in prefixes:
                if len(prefix) <= 3:
                    if token == prefix:
                        count += 1
                        seen.add(token)
                        break
                elif token.startswith(prefix):
                    count += 1
                    seen.add(token)
                    break
        return count

    @staticmethod
    def _matches_any(text: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(p, text) for p in patterns)

    @staticmethod
    def _classify_reasoning_mode(text: str) -> ReasoningMode:
        if any(re.search(p, text) for p in _ULTRATHINK_PATTERNS):
            return ReasoningMode.ULTRATHINK
        if any(re.search(p, text) for p in _RELATIONAL_PATTERNS):
            return ReasoningMode.RELATIONAL
        return ReasoningMode.SIMPLE

    @staticmethod
    def _stem_candidates(token: str) -> list[str]:
        """Return candidate stems for fuzzy term matching.

        Produces multiple plausible base forms so at least one is likely
        to match the canonical form in the term dictionaries.
        """
        if len(token) <= 3:
            return []
        candidates: list[str] = []
        # ies → y  (vulnerabilities → vulnerability, policies → policy)
        if token.endswith("ies") and len(token) > 5:
            candidates.append(token[:-3] + "y")
        # ied → y  (classified → classify)
        if token.endswith("ied") and len(token) > 5:
            candidates.append(token[:-3] + "y")
        # Strip 's' — most common English plural (services → service)
        if token.endswith("s") and not token.endswith("ss") and len(token) > 4:
            candidates.append(token[:-1])
        # Strip 'es' — for words like patches → patch, switches → switch
        if token.endswith("es") and not token.endswith("ies") and len(token) > 4:
            candidates.append(token[:-2])
        # Strip 'ed' + silent-e recovery (deployed → deploy, configured → configure)
        if token.endswith("ed") and not token.endswith("ied") and len(token) > 4:
            base = token[:-2]
            candidates.append(base)
            if len(base) >= 3:
                candidates.append(base + "e")
        # Strip 'ing' + silent-e recovery (monitoring → monitor, configuring → configure)
        if token.endswith("ing") and len(token) > 5:
            base = token[:-3]
            candidates.append(base)
            if len(base) >= 3:
                candidates.append(base + "e")
        # Strip 'tion'/'sion' (encryption → encrypt)
        for suffix in ("tion", "sion"):
            if token.endswith(suffix) and len(token) - 4 >= 3:
                candidates.append(token[:-4])
        # Strip 'ment' (deployment → deploy)
        if token.endswith("ment") and len(token) > 6:
            candidates.append(token[:-4])
        # Strip 'ness' (weakness → weak)
        if token.endswith("ness") and len(token) > 6:
            candidates.append(token[:-4])
        # Strip 'able'/'ible' (configurable → configur, accessible → access)
        for suffix in ("able", "ible"):
            if token.endswith(suffix) and len(token) - 4 >= 3:
                candidates.append(token[:-4])
                candidates.append(token[:-4] + "e")
        # Strip 'al' (internal → intern, external → extern)
        if token.endswith("al") and not token.endswith("ial") and len(token) > 5:
            candidates.append(token[:-2])
        # Strip 'ly' (remotely → remote)
        if token.endswith("ly") and len(token) > 4:
            candidates.append(token[:-2])
        # Strip 'ous' (malicious → malici — not useful, but catches some)
        if token.endswith("ous") and len(token) > 5:
            candidates.append(token[:-3])
        # Strip 'ive' (sensitive → sensit — not useful, but catches some)
        if token.endswith("ive") and len(token) > 5:
            candidates.append(token[:-3])
            candidates.append(token[:-3] + "e")
        return candidates

    @staticmethod
    def _normalize(message: str) -> str:
        cleaned = re.sub(r"[^a-z0-9\s\-&]", " ", message.lower())
        return " ".join(cleaned.strip().split())
