"""LLM-powered remediation generation service."""

from __future__ import annotations

from time import perf_counter
from uuid import UUID

import structlog
from sqlalchemy.orm import Session

from app.core.config import settings
from app.slices.chatbot.infrastructure.ollama_client import OllamaClient
from app.slices.cti.models import (
    ArticleCve,
    CtiArticle,
    CtiArticleAttackTechnique,
    CtiArticleTag,
    Cve,
)
from app.slices.cti.models.entity import ThreatEntity
from app.slices.ioc.models import Ioc
from app.slices.remediation.models import LlmGeneration
from app.slices.remediation.prompts.remediation import (
    REMEDIATION_SYSTEM_PROMPT,
    REMEDIATION_USER_PROMPT,
)

logger = structlog.get_logger(__name__)

PROMPT_VERSION = "llm-remediation-v1"
MODEL_NAME_LLM = "qwen3-4b-remediation-v1"
MODEL_NAME_FALLBACK = "fallback-template-v1"
MODEL_NAME_DETERMINISTIC = "deterministic-remediation-v1"

DEFAULT_MAX_TOKENS = 1000
DEFAULT_TEMPERATURE = 0.45


# ── Context formatters ───────────────────────────────────────────


def _format_cve_details(cves: list[Cve]) -> str:
    if not cves:
        return "No CVEs associated with this threat."
    lines: list[str] = []
    for cve in cves[:8]:
        parts = [cve.cve_id]
        if cve.cvss_base_score is not None:
            parts.append(f"CVSS {cve.cvss_base_score:.1f} ({cve.cvss_severity or 'unknown'})")
        if cve.epss_score is not None:
            parts.append(f"EPSS {cve.epss_score:.4f}")
        if cve.epss_percentile is not None:
            parts.append(f"percentile {cve.epss_percentile:.1%}")
        if cve.in_kev:
            parts.append("**IN CISA KEV**")
        line = " | ".join(parts)
        if cve.description:
            line += f"\n  {cve.description[:200].strip()}"
        lines.append(f"- {line}")
    return "\n".join(lines)


def _format_attack_techniques(techniques: list[CtiArticleAttackTechnique]) -> str:
    if not techniques:
        return "No MITRE ATT&CK techniques mapped."
    lines: list[str] = []
    for t in techniques[:10]:
        name = t.technique_name or "unknown"
        conf = f" (confidence: {t.confidence:.0%})" if t.confidence else ""
        lines.append(f"- {t.technique_id} {name}{conf}")
    return "\n".join(lines)


def _format_iocs(iocs: list[Ioc]) -> str:
    if not iocs:
        return "No IOCs extracted."
    return "\n".join(f"- [{ioc.ioc_type}] {ioc.value}" for ioc in iocs[:10])


def _format_tags(tags: list[CtiArticleTag]) -> str:
    if not tags:
        return "No classification tags."
    return ", ".join(t.label for t in tags[:8])


def _format_entities(entities: list[ThreatEntity]) -> str:
    if not entities:
        return "No threat entities extracted."
    return "\n".join(f"- [{e.entity_type}] {e.value}" for e in entities[:8])


def _build_summary(article: CtiArticle) -> str:
    if article.canonical_summary:
        return article.canonical_summary[:600]
    if article.cleaned_content:
        return article.cleaned_content[:600]
    return "No detailed content available."


# ── Prompt assembly ──────────────────────────────────────────────


def build_prompt(
    *,
    article: CtiArticle,
    cves: list[Cve],
    iocs: list[Ioc],
    tags: list[CtiArticleTag],
    techniques: list[CtiArticleAttackTechnique],
    entities: list[ThreatEntity],
) -> str:
    """Assemble the full prompt from CTI data."""
    user_block = REMEDIATION_USER_PROMPT.format(
        title=article.title or "Untitled threat",
        summary=_build_summary(article),
        cve_details=_format_cve_details(cves),
        attack_techniques=_format_attack_techniques(techniques),
        iocs=_format_iocs(iocs),
        tags=_format_tags(tags),
        entities=_format_entities(entities),
    )
    return f"{REMEDIATION_SYSTEM_PROMPT}\n\n{user_block}"


# ── Confidence ───────────────────────────────────────────────────


def compute_confidence(
    *,
    article: CtiArticle,
    cves: list[Cve],
    iocs: list[Ioc],
    tags: list[CtiArticleTag],
    llm_generated: bool,
) -> float:
    score = 0.45
    if article.cleaned_content and article.cleaned_content.strip():
        score += 0.15
    if cves:
        score += 0.15
    if iocs:
        score += 0.10
    if tags:
        score += 0.10
    if llm_generated:
        score += 0.05
    return min(score, 0.98)


# ── Service ──────────────────────────────────────────────────────


class RemediationGenerationService:
    """Generates remediation content via LLM with deterministic fallback."""

    def __init__(self, client: OllamaClient) -> None:
        self._client = client

    async def generate(
        self,
        *,
        article: CtiArticle,
        cves: list[Cve],
        iocs: list[Ioc],
        tags: list[CtiArticleTag],
        techniques: list[CtiArticleAttackTechnique],
        entities: list[ThreatEntity],
        user_id: UUID,
        db: Session,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = DEFAULT_TEMPERATURE,
    ) -> tuple[str, float, str, str]:
        """Generate remediation content.

        Returns (content, confidence, prompt_version, model_name).
        Falls back to deterministic template on LLM failure.
        """
        prompt = build_prompt(
            article=article,
            cves=cves,
            iocs=iocs,
            tags=tags,
            techniques=techniques,
            entities=entities,
        )

        t0 = perf_counter()
        try:
            content = await self._client.generate_text(
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                think=False,
            )
            elapsed_ms = int((perf_counter() - t0) * 1000)

            if not content or len(content.strip()) < 50:
                logger.warning("remediation_llm_empty_response", article_id=str(article.id))
                raise ValueError("LLM returned empty or too-short response")

            confidence = compute_confidence(
                article=article, cves=cves, iocs=iocs, tags=tags, llm_generated=True,
            )

            self._track_generation(
                db=db, user_id=user_id, article_id=article.id,
                status="success",
                prompt_tokens=len(prompt.split()),
                output_tokens=len(content.split()),
                latency_ms=elapsed_ms,
            )

            logger.info(
                "remediation_llm_success",
                article_id=str(article.id),
                output_tokens=len(content.split()),
                latency_ms=elapsed_ms,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return content.strip(), confidence, PROMPT_VERSION, MODEL_NAME_LLM

        except Exception as exc:
            elapsed_ms = int((perf_counter() - t0) * 1000)
            logger.warning(
                "remediation_llm_fallback",
                article_id=str(article.id),
                error=str(exc),
                latency_ms=elapsed_ms,
            )
            self._track_generation(
                db=db, user_id=user_id, article_id=article.id,
                status="failed",
                prompt_tokens=len(prompt.split()),
                output_tokens=0,
                latency_ms=elapsed_ms,
                error_message=str(exc)[:500],
            )
            return self._deterministic_fallback(
                article=article, cves=cves, iocs=iocs, tags=tags,
            )

    # ── Deterministic fallback (original logic) ──────────────────

    def _deterministic_fallback(
        self,
        *,
        article: CtiArticle,
        cves: list[Cve],
        iocs: list[Ioc],
        tags: list[CtiArticleTag],
    ) -> tuple[str, float, str, str]:
        has_context = bool(article.cleaned_content and article.cleaned_content.strip())
        model_name = MODEL_NAME_DETERMINISTIC if has_context else MODEL_NAME_FALLBACK

        confidence = compute_confidence(
            article=article, cves=cves, iocs=iocs, tags=tags, llm_generated=False,
        )

        top_cves = [cve.cve_id for cve in cves[:5]]
        top_iocs = [ioc.value for ioc in iocs[:8]]
        top_tags = [tag.label for tag in tags[:6]]

        lines = [
            f"Threat: {article.title}",
            "",
            "Immediate actions:",
            "1. Contain exposed systems and isolate suspicious hosts from production segments.",
            "2. Rotate credentials and revoke potentially compromised access tokens.",
            "3. Patch or mitigate vulnerable services referenced by this intelligence.",
            "4. Increase monitoring for listed indicators and related lateral movement behavior.",
            "",
        ]
        if top_cves:
            lines.extend(["Priority CVEs:", *[f"- {cid}" for cid in top_cves], ""])
        if top_iocs:
            lines.extend(["Monitor IOCs:", *[f"- {v}" for v in top_iocs], ""])
        if top_tags:
            lines.extend(["Threat themes:", *[f"- {t}" for t in top_tags], ""])
        if has_context:
            excerpt = " ".join(article.cleaned_content.split())[:420]
            lines.extend(["Context excerpt:", excerpt, ""])
        else:
            lines.extend([
                "Context note:",
                "Detailed cleaned article content is unavailable; guidance is template-level and requires analyst review.",
                "",
            ])
        lines.extend([
            "Validation checklist:",
            "- Confirm exploited assets and business impact.",
            "- Map controls to MITRE ATT&CK techniques extracted for this article.",
            "- Track remediation completion and residual risk in ticket workflow.",
        ])
        return "\n".join(lines).strip(), confidence, "cti-remediation-v1", model_name

    # ── LLM usage tracking ───────────────────────────────────────

    @staticmethod
    def _track_generation(
        *,
        db: Session,
        user_id: UUID,
        article_id: UUID,
        status: str,
        prompt_tokens: int,
        output_tokens: int,
        latency_ms: int,
        error_message: str | None = None,
    ) -> None:
        record = LlmGeneration(
            generation_type="remediation",
            model_name=settings.ollama_model,
            prompt_version=PROMPT_VERSION,
            input_tokens=prompt_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            status=status,
            error_message=error_message,
            user_id=user_id,
            reference_id=article_id,
        )
        db.add(record)
