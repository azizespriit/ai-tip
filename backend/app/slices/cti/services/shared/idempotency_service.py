"""Idempotency and in-flight lock helpers for Stage-1."""

from __future__ import annotations

import hashlib
from uuid import UUID

from app.core.config import settings
from app.core.infrastructure.cache.redis_client import redis_client
from app.slices.cti.constants import LOCK_KEY_ITEM, LOCK_KEY_SOURCE
from app.slices.cti.repositories import ArticleRepository, RawArtifactRepository


class IdempotencyService:
    def __init__(self, article_repository: ArticleRepository, raw_artifact_repository: RawArtifactRepository) -> None:
        self.article_repository = article_repository
        self.raw_artifact_repository = raw_artifact_repository

    def _item_key(self, source_id: str, source_item_id: str | None, canonical_url: str | None) -> str:
        raw = f"{source_id}|{source_item_id or ''}|{canonical_url or ''}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def acquire_source_lock(self, source_id: str) -> bool:
        key = LOCK_KEY_SOURCE.format(source_id=source_id)
        return bool(redis_client.set(key, "1", nx=True, ex=settings.cti_source_lock_seconds))

    def release_source_lock(self, source_id: str) -> None:
        redis_client.delete(LOCK_KEY_SOURCE.format(source_id=source_id))

    def acquire_item_lock(self, source_id: str, source_item_id: str | None, canonical_url: str | None) -> bool:
        key = LOCK_KEY_ITEM.format(source_id=source_id, item_key=self._item_key(source_id, source_item_id, canonical_url))
        return bool(redis_client.set(key, "1", nx=True, ex=settings.cti_item_lock_seconds))

    def release_item_lock(self, source_id: str, source_item_id: str | None, canonical_url: str | None) -> None:
        key = LOCK_KEY_ITEM.format(source_id=source_id, item_key=self._item_key(source_id, source_item_id, canonical_url))
        redis_client.delete(key)

    def seen_source_item(self, *, source_id: UUID, source_item_id: str | None) -> bool:
        if not source_item_id:
            return False
        return self.raw_artifact_repository.get_by_source_item(source_id=source_id, source_item_id=source_item_id) is not None

    def seen_canonical_url(self, canonical_url: str | None) -> bool:
        if not canonical_url:
            return False
        return self.article_repository.get_article_by_canonical_url(canonical_url) is not None
