"""Service orchestration for deterministic scoring with cache + persistence."""

from __future__ import annotations

import json
from math import ceil
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select

from app.core.common.exceptions import NotFoundError
from app.core.config import settings
from app.core.infrastructure.cache.redis_client import redis_client
from app.slices.scoring.constants import SCORE_CACHE_KEY_PREFIX
from app.slices.scoring.engine import ArchitectureMatchResult, compute_scores
from app.slices.scoring.models import ArchitectureMatch, ThreatScore
from app.slices.scoring.repository import SCORABLE_ARTICLE_STATUSES, ScoringRepository
from app.slices.notification.services.email_service import EmailNotificationService


logger = structlog.get_logger(__name__)

_email_service = EmailNotificationService()


class ScoringService:
    def __init__(self, repository: ScoringRepository) -> None:
        self.repository = repository
        self.cache_ttl_seconds = settings.scoring_cache_ttl_seconds

    # ------------------------------------------------------------------
    # Public API methods (router-facing)
    # ------------------------------------------------------------------

    def list_scores(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        severity_label: str | None,
    ) -> dict[str, Any]:
        rows, total = self.repository.list_scores(
            user_id=user_id,
            page=page,
            page_size=page_size,
            severity_label=severity_label,
        )
        pages = ceil(total / page_size) if total > 0 else 1
        return {
            "items": [self._serialize_score(row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    def get_score_detail(
        self,
        *,
        article_id: UUID,
        user_id: UUID,
        refresh: bool = False,
    ) -> dict[str, Any]:
        score = self.repository.get_score(article_id=article_id, user_id=user_id)
        article_updated_at, profile_created_at = self.repository.get_freshness_dependencies(
            article_id=article_id,
            user_id=user_id,
        )
        if article_updated_at is None:
            raise NotFoundError(detail="CTI article not found", error_code="CTI_ARTICLE_NOT_FOUND")

        if not refresh and score is not None and not self._is_stale(
            score=score,
            article_updated_at=article_updated_at,
            profile_created_at=profile_created_at,
        ):
            cached = self._get_cached_score(article_id=article_id, user_id=user_id)
            if cached is not None:
                return cached
            matches = self.repository.get_matches_for_score(score_id=score.id)
            payload = {
                "score": self._serialize_score(score),
                "matches": [self._serialize_match(row) for row in matches],
            }
            self._set_cached_score(article_id=article_id, user_id=user_id, payload=payload)
            return payload

        return self.compute_and_persist(article_id=article_id, user_id=user_id)

    def get_batch_scores(
        self,
        *,
        article_ids: list[UUID],
        user_id: UUID,
        refresh: bool = False,
    ) -> dict[str, Any]:
        details: list[dict[str, Any]] = []
        missing_article_ids: list[UUID] = []
        for article_id in article_ids:
            try:
                detail = self.get_score_detail(article_id=article_id, user_id=user_id, refresh=refresh)
            except NotFoundError:
                missing_article_ids.append(article_id)
                continue
            details.append(detail)
        return {
            "requested": len(article_ids),
            "returned": len(details),
            "missing_article_ids": missing_article_ids,
            "items": details,
        }

    def get_explanation(
        self,
        *,
        article_id: UUID,
        user_id: UUID,
        refresh: bool = False,
    ) -> dict[str, Any]:
        detail = self.get_score_detail(article_id=article_id, user_id=user_id, refresh=refresh)
        score = detail["score"]
        return {
            "article_id": score["article_id"],
            "user_id": score["user_id"],
            "relevance_score": score["relevance_score"],
            "risk_score": score["risk_score"],
            "severity_label": score["severity_label"],
            "computed_at": score["computed_at"],
            "score_explanation": score["score_explanation"],
            "score_breakdown": score["score_breakdown"],
            "architecture_matches": detail["matches"],
        }

    def get_distribution(self, *, user_id: UUID) -> dict[str, int]:
        return self.repository.severity_distribution(user_id=user_id)

    # ------------------------------------------------------------------
    # Recalculation methods (worker-facing)
    # ------------------------------------------------------------------

    def recalculate_user_scores(
        self,
        *,
        user_id: UUID,
        batch_size: int | None = None,
    ) -> dict[str, int]:
        size = max(1, int(batch_size or settings.scoring_recalc_batch_size))
        success = 0
        failed = 0
        processed = 0
        self.invalidate_user_cache(user_id=user_id)

        offset = 0
        while True:
            article_ids = self.repository.list_scorable_article_ids(
                statuses=SCORABLE_ARTICLE_STATUSES,
                offset=offset,
                limit=size,
            )
            if not article_ids:
                break
            for article_id in article_ids:
                processed += 1
                try:
                    self.compute_and_persist(article_id=article_id, user_id=user_id)
                    success += 1
                except Exception:  # noqa: BLE001
                    failed += 1
                    logger.exception(
                        "scoring_recalc_user_article_failed",
                        user_id=str(user_id),
                        article_id=str(article_id),
                    )
            offset += len(article_ids)

        return {
            "processed": processed,
            "success": success,
            "failed": failed,
        }

    def compute_and_persist(self, *, article_id: UUID, user_id: UUID) -> dict[str, Any]:
        context = self.repository.build_scoring_context(article_id=article_id, user_id=user_id)
        if context is None:
            raise NotFoundError(detail="CTI article not found", error_code="CTI_ARTICLE_NOT_FOUND")

        previous_score = self.repository.get_score(article_id=article_id, user_id=user_id)
        previous_severity = previous_score.severity_label if previous_score is not None else None

        computed = compute_scores(context.payload)
        score = self.repository.upsert_score(
            article_id=article_id,
            user_id=user_id,
            relevance_score=computed.relevance_score,
            risk_score=computed.risk_score,
            severity_label=computed.severity_label,
            score_explanation=computed.score_explanation,
            score_breakdown=computed.score_breakdown,
            matches=[self._match_result_to_dict(row) for row in computed.matches],
        )
        matches = self.repository.get_matches_for_score(score_id=score.id)
        payload = {
            "score": self._serialize_score(score),
            "matches": [self._serialize_match(row) for row in matches],
        }
        self.invalidate_article_cache(article_id=article_id, user_id=user_id)
        self._set_cached_score(article_id=article_id, user_id=user_id, payload=payload)
        logger.info(
            "scoring_computed",
            article_id=str(article_id),
            user_id=str(user_id),
            relevance_score=computed.relevance_score,
            risk_score=computed.risk_score,
            severity=computed.severity_label,
        )

        # Trigger critical alert email only on transition into "critical".
        # If the article was already critical, skip to avoid re-sending on every recomputation.
        if computed.severity_label == "critical" and previous_severity != "critical":
            self._trigger_critical_email(
                article_id=article_id,
                user_id=user_id,
                relevance_score=computed.relevance_score,
                risk_score=computed.risk_score,
                severity_label=computed.severity_label,
                score_explanation=computed.score_explanation,
            )

        return payload

    # ------------------------------------------------------------------
    # Critical email notification
    # ------------------------------------------------------------------

    def _trigger_critical_email(
        self,
        *,
        article_id: UUID,
        user_id: UUID,
        relevance_score: float,
        risk_score: float,
        severity_label: str,
        score_explanation: str | None,
    ) -> None:
        try:
            from app.slices.auth.models.models import User
            from app.slices.cti.models import ArticleCve, CtiArticle, Cve
            from app.slices.remediation.models import Remediation

            db = self.repository.db

            user = db.execute(
                select(User).where(User.id == user_id)
            ).scalar_one_or_none()
            if user is None:
                logger.warning("critical_email_no_user", user_id=str(user_id))
                return

            article = db.execute(
                select(CtiArticle).where(CtiArticle.id == article_id)
            ).scalar_one_or_none()
            if article is None:
                return

            cve_rows = list(
                db.execute(
                    select(Cve)
                    .join(ArticleCve, ArticleCve.cve_id == Cve.id)
                    .where(ArticleCve.article_id == article_id)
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
                .where(Remediation.article_id == article_id, Remediation.user_id == user_id)
                .limit(1)
            ).scalar_one_or_none()
            remediation_content = remediation.content if remediation else None

            import asyncio
            asyncio.run(_email_service.send_critical_alert(
                recipient_email=user.email,
                recipient_name=user.full_name,
                article_title=article.title or "Untitled Threat",
                article_url=article.url,
                severity_label=severity_label,
                relevance_score=relevance_score,
                risk_score=risk_score,
                cves=cves_payload,
                remediation_content=remediation_content,
                score_explanation=score_explanation,
                article_id=article_id,
            ))

            logger.info(
                "critical_email_scheduled",
                recipient=user.email,
                article_id=str(article_id),
            )
        except Exception:
            logger.exception("critical_email_trigger_failed", article_id=str(article_id), user_id=str(user_id))

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    def invalidate_article_cache(self, *, article_id: UUID, user_id: UUID) -> None:
        try:
            redis_client.delete(self._cache_key(article_id=article_id, user_id=user_id))
        except Exception:  # noqa: BLE001
            logger.warning("scoring_cache_delete_failed", article_id=str(article_id), user_id=str(user_id))

    def invalidate_user_cache(self, *, user_id: UUID) -> None:
        pattern = f"{SCORE_CACHE_KEY_PREFIX}:*:{user_id}"
        try:
            keys = list(redis_client.scan_iter(match=pattern, count=200))
            if keys:
                redis_client.delete(*keys)
        except Exception:  # noqa: BLE001
            logger.warning("scoring_cache_user_invalidation_failed", user_id=str(user_id))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_stale(
        *,
        score: ThreatScore,
        article_updated_at,
        profile_created_at,
    ) -> bool:
        if score.computed_at is None:
            return True
        if article_updated_at is not None and score.computed_at < article_updated_at:
            return True
        if profile_created_at is not None and score.computed_at < profile_created_at:
            return True
        return False

    @staticmethod
    def _match_result_to_dict(match: ArchitectureMatchResult) -> dict[str, Any]:
        return {
            "asset_id": match.asset_id,
            "zone_name": match.zone_name,
            "asset_name": match.asset_name,
            "match_type": match.match_type,
            "confidence": match.confidence,
            "matched_text": match.matched_text,
        }

    @staticmethod
    def _serialize_score(score: ThreatScore) -> dict[str, Any]:
        return {
            "id": score.id,
            "article_id": score.article_id,
            "user_id": score.user_id,
            "relevance_score": float(score.relevance_score),
            "risk_score": float(score.risk_score),
            "severity_label": score.severity_label,
            "score_explanation": score.score_explanation,
            "score_breakdown": score.score_breakdown,
            "computed_at": score.computed_at.isoformat() if score.computed_at is not None else None,
        }

    @staticmethod
    def _serialize_match(match: ArchitectureMatch) -> dict[str, Any]:
        return {
            "id": match.id,
            "score_id": match.score_id,
            "asset_id": match.asset_id,
            "zone_name": match.zone_name,
            "asset_name": match.asset_name,
            "match_type": match.match_type,
            "confidence": float(match.confidence),
            "matched_text": match.matched_text,
        }

    def _cache_key(self, *, article_id: UUID, user_id: UUID) -> str:
        return f"{SCORE_CACHE_KEY_PREFIX}:{article_id}:{user_id}"

    def _get_cached_score(self, *, article_id: UUID, user_id: UUID) -> dict[str, Any] | None:
        try:
            raw = redis_client.get(self._cache_key(article_id=article_id, user_id=user_id))
        except Exception:  # noqa: BLE001
            logger.warning("scoring_cache_read_failed", article_id=str(article_id), user_id=str(user_id))
            return None
        if not raw:
            return None
        try:
            text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
            payload = json.loads(text)
            if isinstance(payload, dict):
                return payload
            return None
        except Exception:  # noqa: BLE001
            return None

    def _set_cached_score(self, *, article_id: UUID, user_id: UUID, payload: dict[str, Any]) -> None:
        try:
            redis_client.setex(
                self._cache_key(article_id=article_id, user_id=user_id),
                int(self.cache_ttl_seconds),
                json.dumps(payload, default=str),
            )
        except Exception:  # noqa: BLE001
            logger.warning("scoring_cache_write_failed", article_id=str(article_id), user_id=str(user_id))
