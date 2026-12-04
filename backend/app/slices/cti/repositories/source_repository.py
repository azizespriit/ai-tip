"""Repository for CTI sources."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import CtiSource

_UNSET = object()


class SourceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_sources(self) -> list[CtiSource]:
        stmt = select(CtiSource).order_by(CtiSource.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def get_source_by_id(self, source_id: UUID) -> CtiSource | None:
        stmt = select(CtiSource).where(CtiSource.id == source_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_source_by_name(self, name: str) -> CtiSource | None:
        stmt = select(CtiSource).where(CtiSource.name == name)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_active_sources(self) -> list[CtiSource]:
        stmt = select(CtiSource).where(CtiSource.is_active.is_(True)).order_by(CtiSource.name.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_first_active_api_source(self, *, api_subtype: Literal["kev", "epss"]) -> CtiSource | None:
        stmt = (
            select(CtiSource)
            .where(
                CtiSource.is_active.is_(True),
                CtiSource.source_type == "api",
                CtiSource.api_subtype == api_subtype,
            )
            .order_by(CtiSource.created_at.asc())
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def _source_matches_scope(self, source: CtiSource, scope: Literal["all", "rss", "kev", "epss"]) -> bool:
        if scope == "all":
            return True
        if scope == "rss":
            return source.source_type == "rss"
        if scope == "kev":
            return source.source_type == "api" and source.api_subtype == "kev"
        if scope == "epss":
            return source.source_type == "api" and source.api_subtype == "epss"
        return False

    def list_due_sources(
        self,
        now: datetime | None = None,
        *,
        scope: Literal["all", "rss", "kev", "epss"] = "all",
    ) -> list[CtiSource]:
        now_utc = (now or datetime.now(UTC)).astimezone(UTC)
        due: list[CtiSource] = []
        for source in self.list_active_sources():
            if not self._source_matches_scope(source, scope):
                continue
            if source.last_fetched_at is None:
                due.append(source)
                continue
            next_due = source.last_fetched_at + timedelta(seconds=source.fetch_interval)
            if next_due <= now_utc:
                due.append(source)
        return due

    def create_source(
        self,
        *,
        name: str,
        source_type: str,
        api_subtype: str | None,
        url: str,
        trust_level: str,
        fetch_interval: int,
        is_active: bool = True,
    ) -> CtiSource:
        source = CtiSource(
            name=name,
            source_type=source_type,
            api_subtype=api_subtype,
            url=url,
            trust_level=trust_level,
            fetch_interval=fetch_interval,
            is_active=is_active,
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def update_source(
        self,
        source: CtiSource,
        *,
        name: str | None = None,
        source_type: str | None = None,
        api_subtype: str | None | object = _UNSET,
        url: str | None = None,
        trust_level: str | None = None,
        fetch_interval: int | None = None,
        is_active: bool | None = None,
        last_fetched_at: datetime | None = None,
    ) -> CtiSource:
        if name is not None:
            source.name = name
        if source_type is not None:
            source.source_type = source_type
        if api_subtype is not _UNSET:
            source.api_subtype = api_subtype
        if url is not None:
            source.url = url
        if trust_level is not None:
            source.trust_level = trust_level
        if fetch_interval is not None:
            source.fetch_interval = fetch_interval
        if is_active is not None:
            source.is_active = is_active
        if last_fetched_at is not None:
            source.last_fetched_at = last_fetched_at
        source.updated_at = datetime.now(UTC)
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def delete_source(self, source: CtiSource) -> None:
        self.db.delete(source)
        self.db.commit()
