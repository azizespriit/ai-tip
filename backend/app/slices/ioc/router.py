"""API router for IOC explorer endpoints."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.common.exceptions import NotFoundError
from app.core.config import settings
from app.core.db.session import SessionLocal
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER
from app.slices.cti.models import CtiArticle, ThreatEntity
from app.slices.ioc.models import Ioc
from app.slices.ioc.schemas import (
    IOCItemResponse,
    IOCListResponse,
    IOCStatsResponse,
    IOCWhitelistToggleResponse,
    ThreatEntityListResponse,
    ThreatEntityResponse,
)

router = APIRouter(prefix=f"{settings.api_prefix}/iocs", tags=["iocs"])


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _parse_datetime(value: str | None, *, is_end_of_day: bool = False) -> datetime | None:
    if not value:
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        if "T" in raw:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
        parsed_date = date.fromisoformat(raw)
        parsed_time = time.max if is_end_of_day else time.min
        return datetime.combine(parsed_date, parsed_time, tzinfo=UTC)
    except ValueError:
        return None


def _apply_ioc_filters(
    stmt,
    *,
    ioc_type: str | None,
    value_search: str | None,
    article_id: UUID | None,
    source_id: UUID | None,
    first_seen_from: str | None,
    first_seen_to: str | None,
    min_confidence: float | None,
    max_confidence: float | None,
    malicious_only: bool,
    include_whitelisted: bool,
):
    if source_id is not None:
        stmt = stmt.join(CtiArticle, CtiArticle.id == Ioc.article_id)
        stmt = stmt.where(CtiArticle.source_id == source_id)
    if ioc_type:
        stmt = stmt.where(Ioc.ioc_type == ioc_type)
    if value_search:
        pattern = f"%{value_search.strip()}%"
        stmt = stmt.where(Ioc.value.ilike(pattern))
    if article_id is not None:
        stmt = stmt.where(Ioc.article_id == article_id)

    parsed_from = _parse_datetime(first_seen_from)
    if parsed_from is not None:
        stmt = stmt.where(Ioc.first_seen_at >= parsed_from)

    parsed_to = _parse_datetime(first_seen_to, is_end_of_day=True)
    if parsed_to is not None:
        stmt = stmt.where(Ioc.first_seen_at <= parsed_to)

    if min_confidence is not None:
        stmt = stmt.where(Ioc.confidence.is_not(None), Ioc.confidence >= min_confidence)
    if max_confidence is not None:
        stmt = stmt.where(Ioc.confidence.is_not(None), Ioc.confidence <= max_confidence)

    if not include_whitelisted:
        stmt = stmt.where(Ioc.is_whitelisted.is_(False))

    if malicious_only:
        # IOC table has no dedicated malicious flag. Use a conservative confidence gate for MVP filtering.
        stmt = stmt.where(Ioc.confidence.is_not(None), Ioc.confidence >= 0.70)

    return stmt


def _apply_ioc_sort(stmt, *, sort_by: str, sort_order: str):
    sort_map = {
        "last_seen_at": Ioc.last_seen_at,
        "first_seen_at": Ioc.first_seen_at,
        "confidence": Ioc.confidence,
        "ioc_type": Ioc.ioc_type,
        "value": Ioc.value,
    }
    field = sort_map.get(sort_by, Ioc.last_seen_at)
    direction = field.asc() if sort_order == "asc" else field.desc()
    return stmt.order_by(direction, Ioc.id.asc())


@router.get("", response_model=IOCListResponse)
def list_iocs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    ioc_type: str | None = None,
    value_search: str | None = None,
    article_id: UUID | None = None,
    source_id: UUID | None = None,
    first_seen_from: str | None = None,
    first_seen_to: str | None = None,
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    max_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    malicious_only: bool = False,
    include_whitelisted: bool = False,
    sort_by: str = Query(default="last_seen_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> IOCListResponse:
    base_stmt = _apply_ioc_filters(
        select(Ioc),
        ioc_type=ioc_type,
        value_search=value_search,
        article_id=article_id,
        source_id=source_id,
        first_seen_from=first_seen_from,
        first_seen_to=first_seen_to,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        malicious_only=malicious_only,
        include_whitelisted=include_whitelisted,
    )
    total = db.execute(select(func.count()).select_from(base_stmt.subquery())).scalar_one()
    stmt = _apply_ioc_sort(base_stmt, sort_by=sort_by, sort_order=sort_order)
    rows = (
        db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    pages = ceil(total / page_size) if total > 0 else 1
    return IOCListResponse(
        items=[IOCItemResponse.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/stats", response_model=IOCStatsResponse)
def get_ioc_stats(
    ioc_type: str | None = None,
    value_search: str | None = None,
    article_id: UUID | None = None,
    source_id: UUID | None = None,
    first_seen_from: str | None = None,
    first_seen_to: str | None = None,
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    max_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    malicious_only: bool = False,
    include_whitelisted: bool = False,
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> IOCStatsResponse:
    filtered = _apply_ioc_filters(
        select(Ioc.ioc_type),
        ioc_type=ioc_type,
        value_search=value_search,
        article_id=article_id,
        source_id=source_id,
        first_seen_from=first_seen_from,
        first_seen_to=first_seen_to,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        malicious_only=malicious_only,
        include_whitelisted=include_whitelisted,
    ).subquery()

    total = db.execute(select(func.count()).select_from(filtered)).scalar_one()
    rows = db.execute(select(filtered.c.ioc_type, func.count()).group_by(filtered.c.ioc_type)).all()
    by_type = {str(ioc_type): int(count) for ioc_type, count in rows}
    return IOCStatsResponse(total=total, by_type=by_type)


@router.get("/export", response_model=list[IOCItemResponse])
def export_iocs(
    ioc_type: str | None = None,
    value_search: str | None = None,
    article_id: UUID | None = None,
    source_id: UUID | None = None,
    first_seen_from: str | None = None,
    first_seen_to: str | None = None,
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    max_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    malicious_only: bool = False,
    include_whitelisted: bool = False,
    sort_by: str = Query(default="last_seen_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=5000, ge=1, le=20000),
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> list[IOCItemResponse]:
    stmt = _apply_ioc_filters(
        select(Ioc),
        ioc_type=ioc_type,
        value_search=value_search,
        article_id=article_id,
        source_id=source_id,
        first_seen_from=first_seen_from,
        first_seen_to=first_seen_to,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        malicious_only=malicious_only,
        include_whitelisted=include_whitelisted,
    )
    stmt = _apply_ioc_sort(stmt, sort_by=sort_by, sort_order=sort_order).limit(limit)
    rows = db.execute(stmt).scalars().all()
    return [IOCItemResponse.model_validate(row) for row in rows]


@router.get("/whitelist", response_model=IOCListResponse)
def list_whitelisted_iocs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> IOCListResponse:
    stmt = select(Ioc).where(Ioc.is_whitelisted.is_(True)).order_by(Ioc.last_seen_at.desc(), Ioc.id.asc())
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = (
        db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
        .scalars()
        .all()
    )
    pages = ceil(total / page_size) if total > 0 else 1
    return IOCListResponse(
        items=[IOCItemResponse.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/entities", response_model=ThreatEntityListResponse)
def list_entities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    entity_type: str | None = None,
    article_id: UUID | None = None,
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> ThreatEntityListResponse:
    stmt = select(ThreatEntity)
    if entity_type:
        stmt = stmt.where(ThreatEntity.entity_type == entity_type)
    if article_id is not None:
        stmt = stmt.where(ThreatEntity.article_id == article_id)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = (
        db.execute(
            stmt.order_by(ThreatEntity.confidence.desc(), ThreatEntity.value.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    pages = ceil(total / page_size) if total > 0 else 1
    items = [
        ThreatEntityResponse(
            id=row.id,
            article_id=row.article_id,
            entity_type=row.entity_type,
            value=row.value,
            confidence=row.confidence,
            extraction_model=row.extraction_model,
            model_version=None,
        )
        for row in rows
    ]
    return ThreatEntityListResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{ioc_id}", response_model=IOCItemResponse)
def get_ioc(
    ioc_id: UUID,
    _reader=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER)),
    db: Session = Depends(get_db_session),
) -> IOCItemResponse:
    row = db.execute(select(Ioc).where(Ioc.id == ioc_id)).scalar_one_or_none()
    if row is None:
        raise NotFoundError(detail="IOC not found", error_code="IOC_NOT_FOUND")
    return IOCItemResponse.model_validate(row)


def _set_whitelist(
    *,
    db: Session,
    ioc_id: UUID,
    is_whitelisted: bool,
) -> IOCWhitelistToggleResponse:
    row = db.execute(select(Ioc).where(Ioc.id == ioc_id)).scalar_one_or_none()
    if row is None:
        raise NotFoundError(detail="IOC not found", error_code="IOC_NOT_FOUND")
    row.is_whitelisted = is_whitelisted
    db.add(row)
    db.commit()
    db.refresh(row)
    return IOCWhitelistToggleResponse(id=row.id, is_whitelisted=row.is_whitelisted)


@router.post("/{ioc_id}/whitelist", response_model=IOCWhitelistToggleResponse)
def whitelist_ioc(
    ioc_id: UUID,
    _writer=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
) -> IOCWhitelistToggleResponse:
    return _set_whitelist(db=db, ioc_id=ioc_id, is_whitelisted=True)


@router.delete("/{ioc_id}/whitelist", response_model=IOCWhitelistToggleResponse)
def unwhitelist_ioc(
    ioc_id: UUID,
    _writer=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    db: Session = Depends(get_db_session),
) -> IOCWhitelistToggleResponse:
    return _set_whitelist(db=db, ioc_id=ioc_id, is_whitelisted=False)
