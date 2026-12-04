"""Detailed article query service for threat and IOC drill-down pages."""

from __future__ import annotations

import re
from typing import Any
from uuid import UUID

from sqlalchemy import select

from app.slices.cti.models import (
    ArticleCve,
    CtiArticle,
    CtiArticleAttackTechnique,
    CtiArticleTag,
    Cve,
    ThreatEntity,
)
from app.slices.ioc.models import Ioc

SUMMARY_MODEL_NAME = "extractive-summary-v1"


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extractive_summary(text: str, *, max_sentences: int = 3, max_chars: int = 900) -> str:
    normalized = _normalize_whitespace(text)
    if not normalized:
        return ""

    sentences = re.split(r"(?<=[.!?])\s+", normalized)
    sentences = [sentence.strip() for sentence in sentences if sentence.strip()]
    if not sentences:
        return normalized[:max_chars]

    selected: list[str] = []
    char_count = 0
    for sentence in sentences:
        if len(selected) >= max_sentences:
            break
        candidate_size = len(sentence) + (1 if selected else 0)
        if selected and char_count + candidate_size > max_chars:
            break
        if not selected and len(sentence) > max_chars:
            selected.append(sentence[:max_chars].strip())
            break
        selected.append(sentence)
        char_count += candidate_size

    summary = " ".join(selected).strip()
    return summary or normalized[:max_chars]


class ArticleDetailService:
    def __init__(self, db) -> None:
        self.db = db

    def get_article_detail(self, *, article_id: UUID) -> dict[str, Any] | None:
        article = self.db.execute(select(CtiArticle).where(CtiArticle.id == article_id)).scalar_one_or_none()
        if article is None:
            return None

        tags = list(
            self.db.execute(
                select(CtiArticleTag)
                .where(CtiArticleTag.article_id == article_id)
                .order_by(CtiArticleTag.score.desc(), CtiArticleTag.label.asc())
            )
            .scalars()
            .all()
        )
        techniques = list(
            self.db.execute(
                select(CtiArticleAttackTechnique)
                .where(CtiArticleAttackTechnique.article_id == article_id)
                .order_by(CtiArticleAttackTechnique.technique_id.asc())
            )
            .scalars()
            .all()
        )
        iocs = list(
            self.db.execute(
                select(Ioc)
                .where(Ioc.article_id == article_id)
                .order_by(Ioc.ioc_type.asc(), Ioc.value.asc())
            )
            .scalars()
            .all()
        )
        entities = list(
            self.db.execute(
                select(ThreatEntity)
                .where(ThreatEntity.article_id == article_id)
                .order_by(ThreatEntity.confidence.desc(), ThreatEntity.value.asc())
            )
            .scalars()
            .all()
        )
        cves = list(
            self.db.execute(
                select(Cve)
                .join(ArticleCve, ArticleCve.cve_id == Cve.id)
                .where(ArticleCve.article_id == article_id)
                .order_by(Cve.cve_id.asc())
            )
            .scalars()
            .all()
        )

        return {
            "id": article.id,
            "source_id": article.source_id,
            "title": article.title,
            "url": article.url,
            "cleaned_content": article.cleaned_content,
            "published_at": article.published_at,
            "status": article.status,
            "language": article.language,
            "word_count": article.word_count,
            "tags": [
                {
                    "label": tag.label,
                    "score": tag.score,
                    "classification_model": tag.classification_model,
                }
                for tag in tags
            ],
            "attack_techniques": [
                {
                    "technique_id": technique.technique_id,
                    "technique_name": technique.technique_name,
                    "matched_keyword": technique.matched_keyword,
                    "mapping_method": technique.mapping_method,
                    "evidence_span": technique.evidence_span,
                    "confidence": technique.confidence,
                }
                for technique in techniques
            ],
            "iocs": [
                {
                    "id": ioc.id,
                    "ioc_type": ioc.ioc_type,
                    "value": ioc.value,
                    "context": ioc.context,
                    "extraction_method": ioc.extraction_method,
                    "confidence": ioc.confidence,
                    "is_whitelisted": ioc.is_whitelisted,
                    "first_seen_at": ioc.first_seen_at,
                    "last_seen_at": ioc.last_seen_at,
                }
                for ioc in iocs
            ],
            "threat_entities": [
                {
                    "id": entity.id,
                    "entity_type": entity.entity_type,
                    "value": entity.value,
                    "confidence": entity.confidence,
                    "extraction_model": entity.extraction_model,
                    "model_version": None,
                }
                for entity in entities
            ],
            "cves": [
                {
                    "id": cve.id,
                    "cve_id": cve.cve_id,
                    "description": cve.description,
                    "cvss_base_score": cve.cvss_base_score,
                    "cvss_severity": cve.cvss_severity,
                    "epss_score": cve.epss_score,
                    "epss_percentile": cve.epss_percentile,
                    "in_kev": cve.in_kev,
                    "kev_date_added": cve.kev_date_added,
                }
                for cve in cves
            ],
            "created_at": article.created_at,
            "updated_at": article.updated_at,
        }

    def get_article_summary(self, *, article_id: UUID) -> dict[str, Any] | None:
        article = self.db.execute(select(CtiArticle).where(CtiArticle.id == article_id)).scalar_one_or_none()
        if article is None:
            return None

        content = article.cleaned_content or article.raw_content or ""
        if not content.strip():
            return None

        summary = _extractive_summary(content)
        if not summary:
            return None

        return {
            "article_id": article.id,
            "summary": summary,
            "model_name": SUMMARY_MODEL_NAME,
            "generated_at": article.updated_at,
        }
