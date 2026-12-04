"""Strict topic policy test matrix.

Tests every gate in TopicPolicyService.classify_strict() and validates
that refusal codes, reasoning modes, and confidence thresholds are correct.
"""

from __future__ import annotations

import pytest

from app.slices.chatbot.constants import RefusalCode, ReasoningMode
from app.slices.chatbot.security.topic_policy import (
    TopicClassification,
    TopicPolicyService,
)


@pytest.fixture()
def policy() -> TopicPolicyService:
    return TopicPolicyService()


# ── Gate 0: Empty / greeting / nicety ──


class TestGreetingGate:
    def test_empty_message_refuses_too_generic(self, policy: TopicPolicyService):
        decision = policy.classify_strict(message="")
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.TOO_GENERIC

    def test_whitespace_only_refuses(self, policy: TopicPolicyService):
        decision = policy.classify_strict(message="   \n\t  ")
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.TOO_GENERIC

    @pytest.mark.parametrize("msg", [
        "hello", "Hi", "Hey there", "Good morning",
        "Good afternoon", "Good evening",
        "Who are you?", "Can you help me?",
        "Thanks", "Thank you", "Bye", "Goodbye",
    ])
    def test_greetings_detected(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.GREETING
        assert decision.refusal_code is None
        assert decision.reasoning_mode == ReasoningMode.SIMPLE


# ── Gate 1: Off-topic detection ──


class TestOffTopicGate:
    @pytest.mark.parametrize("msg", [
        "What is the football score?",
        "Tell me a movie recipe",
        "What's the weather like?",
        "Tell me about bitcoin crypto",
        "Who won the election?",
    ])
    def test_off_topic_refused_as_not_cyber(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.NOT_CYBER

    def test_off_topic_with_cyber_passes(self, policy: TopicPolicyService):
        # "firewall" is cyber, so off-topic gate does not trigger
        decision = policy.classify_strict(message="football and firewall security zone")
        assert decision.classification != TopicClassification.REFUSE or decision.refusal_code != RefusalCode.NOT_CYBER


# ── Gate 2: Cybersecurity domain gate ──


class TestCyberGate:
    @pytest.mark.parametrize("msg", [
        "How to bake a chocolate cake with precision",
        "Describe the lifecycle of a butterfly insect",
    ])
    def test_no_cyber_no_doc_terms_refused(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.NOT_CYBER


# ── Gate 3: Document-relevance gate ──


class TestDocumentRelevanceGate:
    @pytest.mark.parametrize("msg", [
        "What is a firewall and how does encryption work in general cybersecurity?",
        "Explain the difference between malware and ransomware types",
    ])
    def test_cyber_but_not_document_related(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.NOT_DOCUMENT_RELATED

    @pytest.mark.parametrize("msg", [
        "What firewall rules protect the DMZ zone in the architecture?",
        "List all network assets in the architecture document",
        "Show the server configuration in the network diagram",
    ])
    def test_cyber_with_doc_terms_passes(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.IN_SCOPE


# ── Gate 4: Too-generic detection ──


class TestTooGenericGate:
    @pytest.mark.parametrize("msg", [
        "security?",
        "firewall",
        "zone",
    ])
    def test_short_messages_refused(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
        # Short cyber-only queries may hit NOT_DOCUMENT_RELATED or TOO_GENERIC
        assert decision.refusal_code in (RefusalCode.TOO_GENERIC, RefusalCode.NOT_DOCUMENT_RELATED)


# ── Gate 5: Speculative detection ──


class TestSpeculativeGate:
    @pytest.mark.parametrize("msg", [
        "What if someone bypasses the firewall zone in the architecture?",
        "What would happen if the DMZ zone server goes down in the network?",
        "Hypothetical scenario about our architecture security controls changing",
        "Predict the impact of removing the firewall from architecture network",
    ])
    def test_speculative_refused(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
        assert decision.refusal_code == RefusalCode.SPECULATIVE


# ── All gates passed: reasoning mode classification ──


class TestReasoningModeClassification:
    def test_simple_mode_default(self, policy: TopicPolicyService):
        decision = policy.classify_strict(
            message="What firewall rules are configured in the DMZ zone?"
        )
        assert decision.classification == TopicClassification.IN_SCOPE
        assert decision.reasoning_mode == ReasoningMode.SIMPLE

    @pytest.mark.parametrize("msg", [
        "What is the relationship between the DMZ zone and internal network?",
        "How does traffic flow between the firewall and the server zone?",
        "Compare the security controls of the DMZ and internal architecture zones",
    ])
    def test_relational_mode(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.IN_SCOPE
        assert decision.reasoning_mode == ReasoningMode.RELATIONAL

    @pytest.mark.parametrize("msg", [
        "Provide a comprehensive analysis of all zones in the architecture",
        "Detailed analysis of the entire architecture security controls and assets",
        "Cross-reference all assets across every zone in the network architecture",
    ])
    def test_ultrathink_mode(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.IN_SCOPE
        assert decision.reasoning_mode == ReasoningMode.ULTRATHINK


# ── Evidence policy enforcement ──


class TestEvidencePolicy:
    """Test the _passes_evidence_policy static method."""

    def _make_chunk(self, *, chunk_index: int, rerank_score: float):
        from app.slices.chatbot.rag.types import RetrievedChunk
        return RetrievedChunk(
            chunk_index=chunk_index,
            text="test",
            retrieval_score=0.5,
            rerank_score=rerank_score,
        )

    def test_simple_passes_with_one_chunk(self):
        from app.slices.chatbot.constants import EVIDENCE_POLICIES
        from app.slices.chatbot.services.chat_service import ChatbotService

        policy = EVIDENCE_POLICIES[ReasoningMode.SIMPLE]
        chunks = [self._make_chunk(chunk_index=0, rerank_score=0.6)]
        assert ChatbotService._passes_evidence_policy(selected=chunks, policy=policy)

    def test_simple_fails_below_threshold(self):
        from app.slices.chatbot.constants import EVIDENCE_POLICIES
        from app.slices.chatbot.services.chat_service import ChatbotService

        policy = EVIDENCE_POLICIES[ReasoningMode.SIMPLE]
        chunks = [self._make_chunk(chunk_index=0, rerank_score=0.2)]
        assert not ChatbotService._passes_evidence_policy(selected=chunks, policy=policy)

    def test_relational_needs_two_distinct_chunks(self):
        from app.slices.chatbot.constants import EVIDENCE_POLICIES
        from app.slices.chatbot.services.chat_service import ChatbotService

        policy = EVIDENCE_POLICIES[ReasoningMode.RELATIONAL]
        one_chunk = [self._make_chunk(chunk_index=0, rerank_score=0.7)]
        assert not ChatbotService._passes_evidence_policy(selected=one_chunk, policy=policy)

        two_chunks = [
            self._make_chunk(chunk_index=0, rerank_score=0.7),
            self._make_chunk(chunk_index=1, rerank_score=0.6),
        ]
        assert ChatbotService._passes_evidence_policy(selected=two_chunks, policy=policy)

    def test_ultrathink_needs_three_chunks_and_mean(self):
        from app.slices.chatbot.constants import EVIDENCE_POLICIES
        from app.slices.chatbot.services.chat_service import ChatbotService

        policy = EVIDENCE_POLICIES[ReasoningMode.ULTRATHINK]
        # Three chunks but low mean
        low_mean = [
            self._make_chunk(chunk_index=0, rerank_score=0.5),
            self._make_chunk(chunk_index=1, rerank_score=0.35),
            self._make_chunk(chunk_index=2, rerank_score=0.3),
        ]
        assert not ChatbotService._passes_evidence_policy(selected=low_mean, policy=policy)

        # Three chunks with good mean
        good_mean = [
            self._make_chunk(chunk_index=0, rerank_score=0.7),
            self._make_chunk(chunk_index=1, rerank_score=0.65),
            self._make_chunk(chunk_index=2, rerank_score=0.6),
        ]
        assert ChatbotService._passes_evidence_policy(selected=good_mean, policy=policy)

    def test_empty_chunks_fail(self):
        from app.slices.chatbot.constants import EVIDENCE_POLICIES
        from app.slices.chatbot.services.chat_service import ChatbotService

        for mode in ReasoningMode:
            policy = EVIDENCE_POLICIES[mode]
            assert not ChatbotService._passes_evidence_policy(selected=[], policy=policy)


# ── Backward compatibility ──


class TestBackwardCompat:
    def test_classify_returns_intent_decision(self, policy: TopicPolicyService):
        """Old classify() still works and returns IntentDecision."""
        from app.slices.chatbot.security.topic_policy import IntentAction, IntentDecision

        decision = policy.classify(message="hello")
        assert isinstance(decision, IntentDecision)
        assert decision.action == IntentAction.STATIC_REPLY

    def test_classify_refuse(self, policy: TopicPolicyService):
        from app.slices.chatbot.security.topic_policy import IntentAction

        decision = policy.classify(message="What is the football score today?")
        assert decision.action == IntentAction.REFUSE

    def test_classify_proceed(self, policy: TopicPolicyService):
        from app.slices.chatbot.security.topic_policy import IntentAction

        decision = policy.classify(
            message="What firewall rules protect the DMZ zone in the architecture?"
        )
        assert decision.action == IntentAction.PROCEED_RAG


# ── Stemmer validation ──


class TestStemmerCoverage:
    """Verify that common English word forms resolve to their base in term sets."""

    @pytest.mark.parametrize("msg", [
        # Plurals that must stem correctly
        "List all network assets in the architecture document",
        "What services are running on the servers?",
        "Show the security zones in the network diagram",
        "What databases are deployed in the architecture?",
        "What configurations are applied to the routers?",
        # Past tense / verb forms
        "What is deployed in the DMZ zone?",
        "How is the network segmented in the architecture?",
        "What is encrypted in the architecture document?",
        # Natural question forms (short but valid)
        "What are the assets?",
        "List all assets",
        "Show the zones",
        "What protocols are used in the architecture?",
        # Terms added in expansion
        "What services are exposed to the internet?",
        "What firewall rules are configured?",
        "What devices are connected to the network?",
        "What interfaces are on the DMZ server?",
        "What credentials are stored in the architecture?",
        "What DNS servers are in the architecture?",
        "What API endpoints are exposed?",
        "What is the public-facing architecture?",
    ])
    def test_architecture_queries_pass_all_gates(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.IN_SCOPE, (
            f"Expected IN_SCOPE for '{msg}', got {decision.classification} "
            f"(refusal_code={decision.refusal_code}, reason={decision.reason})"
        )

    @pytest.mark.parametrize("msg", [
        "explain coronavirus spread patterns",
        "what is my name please",
        "write me a poem about the ocean",
        "how to cook a steak medium rare",
    ])
    def test_non_architecture_queries_still_refused(self, policy: TopicPolicyService, msg: str):
        decision = policy.classify_strict(message=msg)
        assert decision.classification == TopicClassification.REFUSE
