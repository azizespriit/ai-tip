"""API router for remediation endpoints consumed by threat detail and remediation pages."""

from __future__ import annotations

from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.common.exceptions import NotFoundError
from app.core.config import settings
from app.core.db.session import SessionLocal
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER
from app.slices.cti.models import ArticleCve, CtiArticle, CtiArticleAttackTechnique, CtiArticleTag, Cve
from app.slices.cti.models.entity import ThreatEntity
from app.slices.ioc.models import Ioc
from app.slices.remediation.models import Remediation
from app.slices.remediation.routers.dependencies import get_remediation_service
from app.slices.remediation.schemas import (
    RemediationListItemResponse,
    RemediationListResponse,
    RemediationQualityFlagResponse,
    RemediationResponse,
    RemediationUpdateRequest,
)
from app.slices.remediation.services import RemediationGenerationService
from app.slices.scoring.models import ThreatScore

router = APIRouter(prefix=f"{settings.api_prefix}/remediations", tags=["remediations"])


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Request body for regeneration ────────────────────────────────


class RegenerateRequest(BaseModel):
    max_tokens: int = Field(default=1000, ge=200, le=2000)
    temperature: float = Field(default=0.45, ge=0.0, le=1.0)


# ── Helpers ──────────────────────────────────────────────────────


def _build_quality_flags(remediation: Remediation) -> list[RemediationQualityFlagResponse]:
    flags: list[RemediationQualityFlagResponse] = []
    if remediation.model_name.startswith("fallback"):
        flags.append(
            RemediationQualityFlagResponse(
                code="llm_unavailable",
                severity="high",
                detail="Remediation used fallback template due missing rich context.",
            )
        )
    if remediation.confidence is None or remediation.confidence < 0.60:
        flags.append(
            RemediationQualityFlagResponse(
                code="low_confidence",
                severity="medium",
                detail="Confidence is below the review threshold.",
            )
        )
    if len(remediation.content.strip()) < 120:
        flags.append(
            RemediationQualityFlagResponse(
                code="short_content",
                severity="low",
                detail="Remediation guidance is short and should be expanded.",
            )
        )
    return flags


def _serialize_remediation(remediation: Remediation) -> RemediationResponse:
    quality_flags = _build_quality_flags(remediation)
    needs_review = len(quality_flags) > 0
    return RemediationResponse(
        id=remediation.id,
        article_id=remediation.article_id,
        user_id=remediation.user_id,
        content=remediation.content,
        confidence=remediation.confidence,
        is_edited=remediation.is_edited,
        prompt_version=remediation.prompt_version,
        model_name=remediation.model_name,
        generated_at=remediation.generated_at,
        updated_at=remediation.updated_at,
        needs_review=needs_review,
        grounding_score=remediation.confidence,
        quality_flags=quality_flags if quality_flags else None,
        evidence_payload=None,
        evidence_citations=None,
    )


def _get_article_or_404(db: Session, *, article_id: UUID) -> CtiArticle:
    article = db.execute(select(CtiArticle).where(CtiArticle.id == article_id)).scalar_one_or_none()
    if article is None:
        raise NotFoundError(detail="CTI article not found", error_code="CTI_ARTICLE_NOT_FOUND")
    return article


def _fetch_article_context(db: Session, article_id: UUID):
    """Fetch all enrichment data for an article."""
    cves = list(
        db.execute(
            select(Cve)
            .join(ArticleCve, ArticleCve.cve_id == Cve.id)
            .where(ArticleCve.article_id == article_id)
            .order_by(Cve.cve_id.asc())
        ).scalars().all()
    )
    iocs = list(
        db.execute(
            select(Ioc)
            .where(Ioc.article_id == article_id)
            .order_by(Ioc.confidence.desc().nullslast(), Ioc.last_seen_at.desc())
            .limit(20)
        ).scalars().all()
    )
    tags = list(
        db.execute(
            select(CtiArticleTag)
            .where(CtiArticleTag.article_id == article_id)
            .order_by(CtiArticleTag.score.desc())
            .limit(10)
        ).scalars().all()
    )
    techniques = list(
        db.execute(
            select(CtiArticleAttackTechnique)
            .where(CtiArticleAttackTechnique.article_id == article_id)
            .order_by(CtiArticleAttackTechnique.confidence.desc().nullslast())
            .limit(10)
        ).scalars().all()
    )
    entities = list(
        db.execute(
            select(ThreatEntity)
            .where(ThreatEntity.article_id == article_id)
            .order_by(ThreatEntity.confidence.desc())
            .limit(10)
        ).scalars().all()
    )
    return cves, iocs, tags, techniques, entities


def _latest_severity_subquery():
    return (
        select(ThreatScore.severity_label)
        .where(
            ThreatScore.article_id == Remediation.article_id,
            ThreatScore.user_id == Remediation.user_id,
        )
        .order_by(ThreatScore.computed_at.desc())
        .limit(1)
        .scalar_subquery()
    )


def _upsert_remediation(
    db: Session,
    *,
    article_id: UUID,
    user_id: UUID,
    content: str,
    confidence: float,
    prompt_version: str,
    model_name: str,
) -> Remediation:
    now = datetime.now(UTC)
    remediation = db.execute(
        select(Remediation).where(
            Remediation.article_id == article_id,
            Remediation.user_id == user_id,
        )
    ).scalar_one_or_none()
    if remediation is None:
        remediation = Remediation(
            article_id=article_id,
            user_id=user_id,
            content=content,
            confidence=confidence,
            is_edited=False,
            prompt_version=prompt_version,
            model_name=model_name,
            generated_at=now,
            updated_at=now,
        )
    else:
        remediation.content = content
        remediation.confidence = confidence
        remediation.is_edited = False
        remediation.prompt_version = prompt_version
        remediation.model_name = model_name
        remediation.generated_at = now
        remediation.updated_at = now
    db.add(remediation)
    db.commit()
    db.refresh(remediation)
    return remediation


# ── Endpoints ────────────────────────────────────────────────────


@router.get("", response_model=RemediationListResponse)
def list_remediations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    search: str | None = None,
    needs_review: bool | None = None,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> RemediationListResponse:
    latest_severity = _latest_severity_subquery()
    stmt = select(
        Remediation,
        CtiArticle.title.label("article_title"),
        CtiArticle.url.label("article_url"),
        latest_severity.label("severity_label"),
    ).join(CtiArticle, CtiArticle.id == Remediation.article_id)

    if current_user.role == ROLE_VIEWER:
        stmt = stmt.where(Remediation.user_id == current_user.id)

    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(CtiArticle.title.ilike(pattern))

    needs_review_expr = or_(
        Remediation.confidence.is_(None),
        Remediation.confidence < 0.65,
        Remediation.model_name.ilike("%fallback%"),
    )
    if needs_review is True:
        stmt = stmt.where(needs_review_expr)
    elif needs_review is False:
        stmt = stmt.where(~needs_review_expr)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(
        stmt.order_by(Remediation.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()

    items = [
        RemediationListItemResponse(
            id=row.Remediation.id,
            article_id=row.Remediation.article_id,
            user_id=row.Remediation.user_id,
            article_title=row.article_title,
            article_url=row.article_url,
            severity_label=row.severity_label,
            confidence=row.Remediation.confidence,
            is_edited=row.Remediation.is_edited,
            grounding_score=row.Remediation.confidence,
            needs_review=(
                row.Remediation.confidence is None
                or row.Remediation.confidence < 0.65
                or row.Remediation.model_name.startswith("fallback")
            ),
            generated_at=row.Remediation.generated_at,
            updated_at=row.Remediation.updated_at,
        )
        for row in rows
    ]
    pages = ceil(total / page_size) if total > 0 else 1
    return RemediationListResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{article_id}", response_model=RemediationResponse)
def get_remediation(
    article_id: UUID,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> RemediationResponse:
    _ = _get_article_or_404(db, article_id=article_id)

    remediation = db.execute(
        select(Remediation)
        .where(Remediation.article_id == article_id, Remediation.user_id == current_user.id)
        .limit(1)
    ).scalar_one_or_none()
    if remediation is None:
        remediation = db.execute(
            select(Remediation)
            .where(Remediation.article_id == article_id)
            .order_by(Remediation.updated_at.desc())
            .limit(1)
        ).scalar_one_or_none()
    if remediation is None:
        raise NotFoundError(detail="Remediation not found for article", error_code="REMEDIATION_NOT_FOUND")
    return _serialize_remediation(remediation)


@router.post("/{article_id}/generate", response_model=RemediationResponse)
async def generate_remediation(
    article_id: UUID,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
    service: RemediationGenerationService = Depends(get_remediation_service),
) -> RemediationResponse:
    article = _get_article_or_404(db, article_id=article_id)
    cves, iocs, tags, techniques, entities = _fetch_article_context(db, article_id)

    content, confidence, prompt_version, model_name = await service.generate(
        article=article, cves=cves, iocs=iocs, tags=tags,
        techniques=techniques, entities=entities,
        user_id=current_user.id, db=db,
    )

    remediation = _upsert_remediation(
        db, article_id=article_id, user_id=current_user.id,
        content=content, confidence=confidence,
        prompt_version=prompt_version, model_name=model_name,
    )
    return _serialize_remediation(remediation)


@router.post("/{article_id}/regenerate", response_model=RemediationResponse)
async def regenerate_remediation(
    article_id: UUID,
    payload: RegenerateRequest | None = None,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
    service: RemediationGenerationService = Depends(get_remediation_service),
) -> RemediationResponse:
    """Regenerate with optional tuning of max_tokens and temperature."""
    params = payload or RegenerateRequest()
    article = _get_article_or_404(db, article_id=article_id)
    cves, iocs, tags, techniques, entities = _fetch_article_context(db, article_id)

    content, confidence, prompt_version, model_name = await service.generate(
        article=article, cves=cves, iocs=iocs, tags=tags,
        techniques=techniques, entities=entities,
        user_id=current_user.id, db=db,
        max_tokens=params.max_tokens,
        temperature=params.temperature,
    )

    remediation = _upsert_remediation(
        db, article_id=article_id, user_id=current_user.id,
        content=content, confidence=confidence,
        prompt_version=prompt_version, model_name=model_name,
    )
    return _serialize_remediation(remediation)


@router.patch("/{article_id}", response_model=RemediationResponse)
def update_remediation(
    article_id: UUID,
    payload: RemediationUpdateRequest,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
) -> RemediationResponse:
    _ = _get_article_or_404(db, article_id=article_id)
    now = datetime.now(UTC)
    remediation = db.execute(
        select(Remediation).where(
            Remediation.article_id == article_id,
            Remediation.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if remediation is None:
        remediation = Remediation(
            article_id=article_id,
            user_id=current_user.id,
            content=payload.content,
            confidence=None,
            is_edited=True,
            prompt_version="manual-v1",
            model_name="manual-edit-v1",
            generated_at=now,
            updated_at=now,
        )
    else:
        remediation.content = payload.content
        remediation.is_edited = True
        remediation.updated_at = now
    db.add(remediation)
    db.commit()
    db.refresh(remediation)
    return _serialize_remediation(remediation)
