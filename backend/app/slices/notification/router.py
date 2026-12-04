"""API router for notification endpoints — manual trigger and test."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db.session import SessionLocal
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST
from app.slices.cti.models import ArticleCve, CtiArticle, Cve
from app.slices.notification.services.email_service import EmailNotificationService
from app.slices.remediation.models import Remediation
from app.slices.scoring.models import ThreatScore

router = APIRouter(prefix=f"{settings.api_prefix}/notifications", tags=["notifications"])


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class SendAlertRequest(BaseModel):
    article_id: UUID


class SendAlertResponse(BaseModel):
    success: bool
    message: str


@router.post("/send-critical-alert", response_model=SendAlertResponse)
async def send_critical_alert(
    payload: SendAlertRequest,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
) -> SendAlertResponse:
    """Manually send a critical alert email for a given article to the current user."""
    article = db.execute(
        select(CtiArticle).where(CtiArticle.id == payload.article_id)
    ).scalar_one_or_none()
    if article is None:
        return SendAlertResponse(success=False, message="Article not found.")

    score = db.execute(
        select(ThreatScore)
        .where(ThreatScore.article_id == payload.article_id, ThreatScore.user_id == current_user.id)
        .order_by(ThreatScore.computed_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    cve_rows = list(
        db.execute(
            select(Cve)
            .join(ArticleCve, ArticleCve.cve_id == Cve.id)
            .where(ArticleCve.article_id == payload.article_id)
        ).scalars().all()
    )
    cves_payload = [
        {
            "cve_id": cve.cve_id,
            "cvss_base_score": float(cve.cvss_base_score) if cve.cvss_base_score is not None else None,
            "cvss_severity": cve.cvss_severity,
            "epss_score": float(cve.epss_score) if cve.epss_score is not None else None,
            "epss_percentile": float(cve.epss_percentile) if cve.epss_percentile is not None else None,
            "in_kev": cve.in_kev or False,
            "description": cve.description,
        }
        for cve in cve_rows
    ]

    remediation = db.execute(
        select(Remediation)
        .where(Remediation.article_id == payload.article_id, Remediation.user_id == current_user.id)
        .limit(1)
    ).scalar_one_or_none()

    service = EmailNotificationService()
    success = await service.send_critical_alert(
        recipient_email=current_user.email,
        recipient_name=current_user.full_name,
        article_title=article.title or "Untitled Threat",
        article_url=article.url,
        severity_label=score.severity_label if score else "critical",
        relevance_score=float(score.relevance_score) if score else 0.0,
        risk_score=float(score.risk_score) if score else 0.0,
        cves=cves_payload,
        remediation_content=remediation.content if remediation else None,
        score_explanation=score.score_explanation if score else None,
        article_id=payload.article_id,
    )

    if success:
        return SendAlertResponse(success=True, message=f"Critical alert sent to {current_user.email}")
    return SendAlertResponse(success=False, message="Failed to send email. Check SMTP configuration.")
