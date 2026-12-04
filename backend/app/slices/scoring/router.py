"""API router for deterministic scoring endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.common.exceptions import AuthorizationError
from app.core.config import settings
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER
from app.slices.scoring.dependencies import get_scoring_service
from app.slices.scoring.schemas import (
    RecalculateScoresResponse,
    ScoreDetailQueryParams,
    ScoreDistributionQueryParams,
    ScoreListQueryParams,
    ScoreRecalculateQueryParams,
    SeverityDistributionResponse,
    ThreatScoreBatchResponse,
    ThreatScoreExplanationResponse,
    ThreatScoreListResponse,
    ThreatScoreWithMatchesResponse,
)
from app.slices.scoring.service import ScoringService
from app.slices.scoring.workers import (
    recalculate_all_scores,
    recalculate_user_scores,
)


router = APIRouter(prefix=f"{settings.api_prefix}/scoring", tags=["scoring"])


def _resolve_effective_user_id(*, current_user, requested_user_id: UUID | None) -> UUID:
    if requested_user_id is None:
        return current_user.id
    if current_user.role != ROLE_ADMIN:
        raise AuthorizationError(
            detail="Only admins can override user_id scope.",
            error_code="SCORING_SCOPE_FORBIDDEN",
        )
    return requested_user_id


@router.get("/scores", response_model=ThreatScoreListResponse)
def list_scores(
    query: ScoreListQueryParams = Depends(),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> ThreatScoreListResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=query.user_id)
    payload = service.list_scores(
        user_id=effective_user_id,
        page=query.page,
        page_size=query.page_size,
        severity_label=query.severity_label,
    )
    return ThreatScoreListResponse.model_validate(payload)


@router.get("/scores/{article_id}", response_model=ThreatScoreWithMatchesResponse)
def get_score_detail(
    article_id: UUID,
    query: ScoreDetailQueryParams = Depends(),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> ThreatScoreWithMatchesResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=query.user_id)
    payload = service.get_score_detail(
        article_id=article_id,
        user_id=effective_user_id,
        refresh=query.refresh,
    )
    return ThreatScoreWithMatchesResponse.model_validate(payload)


@router.get("/article/{article_id}", response_model=ThreatScoreWithMatchesResponse)
def get_score_detail_alias(
    article_id: UUID,
    query: ScoreDetailQueryParams = Depends(),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> ThreatScoreWithMatchesResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=query.user_id)
    payload = service.get_score_detail(
        article_id=article_id,
        user_id=effective_user_id,
        refresh=query.refresh,
    )
    return ThreatScoreWithMatchesResponse.model_validate(payload)


@router.get("/batch", response_model=ThreatScoreBatchResponse)
def get_score_batch(
    article_ids: list[UUID] = Query(default=[]),
    refresh: bool = Query(default=False),
    user_id: UUID | None = Query(default=None),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> ThreatScoreBatchResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=user_id)
    payload = service.get_batch_scores(
        article_ids=article_ids,
        user_id=effective_user_id,
        refresh=refresh,
    )
    return ThreatScoreBatchResponse.model_validate(payload)


@router.get("/explanation/{article_id}", response_model=ThreatScoreExplanationResponse)
def get_score_explanation(
    article_id: UUID,
    query: ScoreDetailQueryParams = Depends(),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> ThreatScoreExplanationResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=query.user_id)
    payload = service.get_explanation(
        article_id=article_id,
        user_id=effective_user_id,
        refresh=query.refresh,
    )
    return ThreatScoreExplanationResponse.model_validate(payload)


@router.get("/distribution", response_model=SeverityDistributionResponse)
def get_severity_distribution(
    query: ScoreDistributionQueryParams = Depends(),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ScoringService = Depends(get_scoring_service),
) -> SeverityDistributionResponse:
    effective_user_id = _resolve_effective_user_id(current_user=current_user, requested_user_id=query.user_id)
    counts = service.get_distribution(user_id=effective_user_id)
    return SeverityDistributionResponse(**counts)


@router.post("/recalculate", response_model=RecalculateScoresResponse, status_code=status.HTTP_202_ACCEPTED)
def recalculate_scores(
    query: ScoreRecalculateQueryParams = Depends(),
    _admin=Depends(require_roles(ROLE_ADMIN)),
) -> RecalculateScoresResponse:
    if query.user_id is None:
        recalculate_all_scores.send(trigger="api_admin_global")
        return RecalculateScoresResponse(message="Threat score recalculation has been scheduled for all profiled users.")

    recalculate_user_scores.send(user_id=str(query.user_id), trigger="api_admin_targeted")
    return RecalculateScoresResponse(message=f"Threat score recalculation has been scheduled for user {query.user_id}.")
