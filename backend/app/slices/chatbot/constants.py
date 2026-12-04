"""Runtime configuration and constants for chatbot slice."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from app.core.config import settings

SLICE_NAME = "chatbot"

SSE_EVENT_START = "start"
SSE_EVENT_STATUS = "status"
SSE_EVENT_TOKEN = "token"
SSE_EVENT_SOURCES = "sources"
SSE_EVENT_DONE = "done"
SSE_EVENT_ERROR = "error"
SSE_EVENT_REFUSAL = "refusal"
SSE_EVENT_METADATA = "metadata"


# ---------------------------------------------------------------------------
# Refusal codes — deterministic, typed, stable across API/SSE/persistence
# ---------------------------------------------------------------------------

class RefusalCode(StrEnum):
    NOT_CYBER = "NOT_CYBER"
    NOT_DOCUMENT_RELATED = "NOT_DOCUMENT_RELATED"
    TOO_GENERIC = "TOO_GENERIC"
    SPECULATIVE = "SPECULATIVE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    STALE_SESSION_DOCUMENT = "STALE_SESSION_DOCUMENT"
    DEPENDENCY_UNAVAILABLE = "DEPENDENCY_UNAVAILABLE"


REFUSAL_MESSAGES: dict[str, str] = {
    RefusalCode.NOT_CYBER: (
        "I only answer cybersecurity questions related to your architecture document. "
        "This question does not appear to be about cybersecurity."
    ),
    RefusalCode.NOT_DOCUMENT_RELATED: (
        "I can only answer questions grounded in your uploaded architecture document. "
        "Please ask about zones, assets, services, or controls described in your document."
    ),
    RefusalCode.TOO_GENERIC: (
        "Your question is too vague for me to answer from the document. "
        "Please be more specific — mention zones, assets, or services by name."
    ),
    RefusalCode.SPECULATIVE: (
        "I do not answer speculative or hypothetical questions. "
        "Please ask about the current state of your architecture as documented."
    ),
    RefusalCode.INSUFFICIENT_EVIDENCE: (
        "I could not find sufficient evidence in your architecture document to answer "
        "this question reliably. Try rephrasing with specific terms from your document."
    ),
    RefusalCode.STALE_SESSION_DOCUMENT: (
        "Your architecture document has changed since this session was created. "
        "Please start a new chat session to use the updated document."
    ),
    RefusalCode.DEPENDENCY_UNAVAILABLE: (
        "A required service is temporarily unavailable. Please try again shortly."
    ),
}


# ---------------------------------------------------------------------------
# Reasoning modes
# ---------------------------------------------------------------------------

class ReasoningMode(StrEnum):
    SIMPLE = "simple"
    RELATIONAL = "relational"
    ULTRATHINK = "ultrathink"


# ---------------------------------------------------------------------------
# Evidence thresholds per reasoning mode
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class EvidencePolicy:
    min_chunks: int
    min_rerank_score: float
    require_distinct_chunks: bool = False
    min_mean_rerank: float | None = None


EVIDENCE_POLICIES: dict[str, EvidencePolicy] = {
    ReasoningMode.SIMPLE: EvidencePolicy(min_chunks=1, min_rerank_score=0.30),
    ReasoningMode.RELATIONAL: EvidencePolicy(
        min_chunks=2, min_rerank_score=0.30, require_distinct_chunks=True,
    ),
    ReasoningMode.ULTRATHINK: EvidencePolicy(
        min_chunks=3, min_rerank_score=0.30, require_distinct_chunks=True,
        min_mean_rerank=0.40,
    ),
}


@dataclass(frozen=True, slots=True)
class ChatbotRuntimeConfig:
    max_history_turns: int
    max_context_messages: int
    query_expansion_count: int
    dense_top_k: int
    lexical_top_k: int
    fusion_top_k: int
    rerank_top_k: int
    dense_score_threshold: float
    rerank_score_threshold: float
    weak_evidence_threshold: float
    grounding_min_score: float
    context_max_words: int
    history_max_words: int
    question_max_words: int
    generation_max_tokens: int
    generation_concurrency: int
    request_retries: int
    request_retry_backoff_seconds: float
    http_max_connections: int
    http_keepalive_connections: int
    session_title_max_length: int = 80
    session_title_max_tokens: int = 24


RUNTIME = ChatbotRuntimeConfig(
    max_history_turns=settings.chatbot_max_history_turns,
    max_context_messages=settings.chatbot_max_history_turns * 2,
    query_expansion_count=settings.chatbot_query_expansion_count,
    dense_top_k=settings.chatbot_dense_top_k,
    lexical_top_k=settings.chatbot_lexical_top_k,
    fusion_top_k=settings.chatbot_fusion_top_k,
    rerank_top_k=settings.chatbot_rerank_top_k,
    dense_score_threshold=settings.chatbot_dense_score_threshold,
    rerank_score_threshold=settings.chatbot_rerank_score_threshold,
    weak_evidence_threshold=settings.chatbot_weak_evidence_threshold,
    grounding_min_score=settings.chatbot_grounding_min_score,
    context_max_words=settings.chatbot_context_max_words,
    history_max_words=settings.chatbot_history_max_words,
    question_max_words=settings.chatbot_question_max_words,
    generation_max_tokens=settings.chatbot_generation_max_tokens,
    generation_concurrency=settings.chatbot_generation_concurrency,
    request_retries=settings.chatbot_request_retries,
    request_retry_backoff_seconds=settings.chatbot_request_retry_backoff_seconds,
    http_max_connections=settings.chatbot_http_max_connections,
    http_keepalive_connections=settings.chatbot_http_keepalive_connections,
)

# Backward-compat aliases kept for existing internal consumers.
MAX_HISTORY_TURNS = RUNTIME.max_history_turns
MAX_CONTEXT_MESSAGES = RUNTIME.max_context_messages
QDRANT_TOP_K = RUNTIME.dense_top_k
QDRANT_SCORE_THRESHOLD = RUNTIME.dense_score_threshold
RERANK_TOP_K = RUNTIME.rerank_top_k
RERANK_SCORE_THRESHOLD = RUNTIME.rerank_score_threshold
MAX_GENERATION_TOKENS = RUNTIME.generation_max_tokens
SESSION_TITLE_MAX_LENGTH = RUNTIME.session_title_max_length
SESSION_TITLE_MAX_TOKENS = RUNTIME.session_title_max_tokens
