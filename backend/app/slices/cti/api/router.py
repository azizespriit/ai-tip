"""CTI API router for Stage-1 fetch and source management."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER
from app.slices.cti.api.dependencies import (
    get_article_detail_service,
    get_article_query_service,
    get_db_session,
    get_ingestion_job_query_service,
    get_ingestion_orchestrator,
    get_source_management_service,
)
from app.slices.cti.api.handlers.article_query_handler import get_article_detail, get_article_summary, list_articles
from app.slices.cti.api.handlers.dashboard_handler import get_dashboard_stats, get_pipeline_health
from app.slices.cti.api.handlers.ingest_handler import trigger_ingestion
from app.slices.cti.api.handlers.job_handler import list_jobs
from app.slices.cti.api.handlers.source_handler import create_source, delete_source, list_sources, update_source
from app.slices.cti.schemas import (
    ArticleDetailResponse,
    ArticleListResponse,
    ArticleSummaryResponse,
    IngestTriggerRequest,
    IngestTriggerResponse,
    IngestionJobListResponse,
    SourceCreateRequest,
    SourceListResponse,
    SourceResponse,
    SourceUpdateRequest,
)
from app.slices.cti.schemas.dashboard import DashboardStatsResponse, PipelineHealthResponse
from app.slices.cti.services.orchestration import IngestionOrchestrator
from app.slices.cti.services.query import (
    ArticleDetailService,
    ArticleQueryService,
    IngestionJobQueryService,
    SourceManagementService,
)


router = APIRouter(prefix=f"{settings.api_prefix}/cti", tags=["cti"])


@router.get("/sources", response_model=SourceListResponse)
def list_cti_sources(
    _admin=Depends(require_roles(ROLE_ADMIN)),
    service: SourceManagementService = Depends(get_source_management_service),
) -> SourceListResponse:
    return list_sources(service)


@router.post("/sources", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
def create_cti_source(
    payload: SourceCreateRequest,
    _admin=Depends(require_roles(ROLE_ADMIN)),
    service: SourceManagementService = Depends(get_source_management_service),
) -> SourceResponse:
    return create_source(payload, service)


@router.patch("/sources/{source_id}", response_model=SourceResponse)
def update_cti_source(
    source_id: UUID,
    payload: SourceUpdateRequest,
    _admin=Depends(require_roles(ROLE_ADMIN)),
    service: SourceManagementService = Depends(get_source_management_service),
) -> SourceResponse:
    return update_source(source_id, payload, service)


@router.delete("/sources/{source_id}", status_code=status.HTTP_200_OK)
def delete_cti_source(
    source_id: UUID,
    _admin=Depends(require_roles(ROLE_ADMIN)),
    service: SourceManagementService = Depends(get_source_management_service),
) -> dict:
    return delete_source(source_id, service)


@router.post("/ingest", response_model=IngestTriggerResponse, status_code=status.HTTP_202_ACCEPTED)
def trigger_cti_ingestion(
    payload: IngestTriggerRequest,
    _admin=Depends(require_roles(ROLE_ADMIN)),
    orchestrator: IngestionOrchestrator = Depends(get_ingestion_orchestrator),
) -> IngestTriggerResponse:
    return trigger_ingestion(payload, orchestrator)


@router.get("/stats", response_model=DashboardStatsResponse)
def get_cti_stats(
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> DashboardStatsResponse:
    return get_dashboard_stats(db, score_user_id=current_user.id)


@router.get("/pipeline/health", response_model=PipelineHealthResponse)
def get_cti_pipeline_health(
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> PipelineHealthResponse:
    return get_pipeline_health(db)


@router.get("/jobs", response_model=IngestionJobListResponse)
def list_cti_ingestion_jobs(
    source_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    _admin=Depends(require_roles(ROLE_ADMIN)),
    service: IngestionJobQueryService = Depends(get_ingestion_job_query_service),
) -> IngestionJobListResponse:
    return list_jobs(service, limit=limit, source_id=source_id)


@router.get("/articles", response_model=ArticleListResponse)
def list_cti_articles(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    source_id: UUID | None = None,
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    severity_label: str | None = None,
    trust_level: str | None = None,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ArticleQueryService = Depends(get_article_query_service),
) -> ArticleListResponse:
    return list_articles(
        service,
        page=page,
        page_size=page_size,
        source_id=source_id,
        status=status,
        category=category,
        search=search,
        date_from=date_from,
        date_to=date_to,
        severity_label=severity_label,
        trust_level=trust_level,
        score_user_id=current_user.id,
    )


@router.get("/articles/{article_id}", response_model=ArticleDetailResponse)
def get_cti_article(
    article_id: UUID,
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ArticleDetailService = Depends(get_article_detail_service),
) -> ArticleDetailResponse:
    return get_article_detail(service, article_id=article_id)


@router.get("/articles/{article_id}/summary", response_model=ArticleSummaryResponse)
def get_cti_article_summary(
    article_id: UUID,
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    service: ArticleDetailService = Depends(get_article_detail_service),
) -> ArticleSummaryResponse:
    return get_article_summary(service, article_id=article_id)


@router.post("/articles/{article_id}/summary/generate")
def generate_cti_article_summary(
    article_id: UUID,
    force: bool = Query(default=False),
    _writer=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ArticleDetailService = Depends(get_article_detail_service),
) -> dict[str, str]:
    _ = force
    summary = get_article_summary(service, article_id=article_id)
    return {"message": f"Summary is available for article {summary.article_id}"}
