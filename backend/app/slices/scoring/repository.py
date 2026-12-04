"""Repository layer for deterministic scoring orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable
from uuid import UUID

from qdrant_client.http import exceptions as qdrant_exceptions
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.infrastructure.vector.qdrant_client import qdrant_client
from app.slices.architecture.models import (
    ArchitectureAsset,
    ArchitectureProfile,
    ArchitectureService as ArchitectureServiceEntity,
    ArchitectureZone,
)
from app.slices.cti.models import ArticleCve, CtiArticle, CtiArticleAttackTechnique, CtiSource, Cve
from app.slices.ioc.models import Ioc
from app.slices.scoring.engine import (
    ArchitectureAssetEvidence,
    AttackTechniqueEvidence,
    CveEvidence,
    IocEvidence,
    ScoringInput,
)
from app.slices.scoring.constants import SCORABLE_ARTICLE_STATUSES
from app.slices.scoring.models import ArchitectureMatch, ThreatScore


@dataclass(slots=True)
class ScoringContext:
    payload: ScoringInput
    article_updated_at: datetime | None
    profile_created_at: datetime | None


class ScoringRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Score reads
    # ------------------------------------------------------------------

    def get_score(self, *, article_id: UUID, user_id: UUID) -> ThreatScore | None:
        stmt = select(ThreatScore).where(ThreatScore.article_id == article_id, ThreatScore.user_id == user_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_matches_for_score(self, *, score_id: UUID) -> list[ArchitectureMatch]:
        stmt = (
            select(ArchitectureMatch)
            .where(ArchitectureMatch.score_id == score_id)
            .order_by(ArchitectureMatch.confidence.desc(), ArchitectureMatch.id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_scores(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        severity_label: str | None,
    ) -> tuple[list[ThreatScore], int]:
        stmt = select(ThreatScore).where(ThreatScore.user_id == user_id)
        if severity_label:
            stmt = stmt.where(ThreatScore.severity_label == severity_label)
        total = self.db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
        rows = (
            self.db.execute(
                stmt.order_by(ThreatScore.computed_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return list(rows), int(total)

    def severity_distribution(self, *, user_id: UUID) -> dict[str, int]:
        rows = (
            self.db.execute(
                select(ThreatScore.severity_label, func.count(ThreatScore.id))
                .where(ThreatScore.user_id == user_id)
                .group_by(ThreatScore.severity_label)
            )
            .all()
        )
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for severity, count in rows:
            if severity in counts:
                counts[severity] = int(count)
        return counts

    def list_scores_for_articles(
        self,
        *,
        user_id: UUID,
        article_ids: Iterable[UUID],
    ) -> list[ThreatScore]:
        article_id_list = list(article_ids)
        if not article_id_list:
            return []
        stmt = (
            select(ThreatScore)
            .where(ThreatScore.user_id == user_id, ThreatScore.article_id.in_(article_id_list))
            .order_by(ThreatScore.computed_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_freshness_dependencies(self, *, article_id: UUID, user_id: UUID) -> tuple[datetime | None, datetime | None]:
        article_updated_at = self.db.execute(
            select(CtiArticle.updated_at).where(CtiArticle.id == article_id).limit(1)
        ).scalar_one_or_none()
        profile_created_at = self.db.execute(
            select(func.max(ArchitectureProfile.created_at)).where(ArchitectureProfile.user_id == user_id)
        ).scalar_one()
        return article_updated_at, profile_created_at

    # ------------------------------------------------------------------
    # Context loading for deterministic engine
    # ------------------------------------------------------------------

    def build_scoring_context(self, *, article_id: UUID, user_id: UUID) -> ScoringContext | None:
        article_row = self.db.execute(
            select(CtiArticle, CtiSource.trust_level)
            .join(CtiSource, CtiSource.id == CtiArticle.source_id)
            .where(CtiArticle.id == article_id)
            .limit(1)
        ).first()
        if article_row is None:
            return None
        article: CtiArticle = article_row[0]
        source_trust_level: str | None = article_row[1]

        cve_rows = (
            self.db.execute(
                select(Cve)
                .join(ArticleCve, ArticleCve.cve_id == Cve.id)
                .where(ArticleCve.article_id == article_id)
            )
            .scalars()
            .all()
        )
        cves = [
            CveEvidence(
                cve_id=row.cve_id,
                in_kev=bool(row.in_kev),
                epss_score=float(row.epss_score) if row.epss_score is not None else None,
                cpe_values=self._extract_cpe_values(row.cpe_matches),
            )
            for row in cve_rows
        ]

        ioc_rows = self.db.execute(select(Ioc).where(Ioc.article_id == article_id)).scalars().all()
        iocs = [IocEvidence(ioc_type=row.ioc_type, value=row.value) for row in ioc_rows]

        technique_rows = (
            self.db.execute(
                select(CtiArticleAttackTechnique).where(CtiArticleAttackTechnique.article_id == article_id)
            )
            .scalars()
            .all()
        )
        attack_techniques = [
            AttackTechniqueEvidence(
                technique_id=row.technique_id,
                technique_name=row.technique_name,
            )
            for row in technique_rows
        ]

        profile = self.db.execute(
            select(ArchitectureProfile).where(ArchitectureProfile.user_id == user_id).limit(1)
        ).scalar_one_or_none()
        zone_names: list[str] = []
        zone_types: list[str] = []
        assets: list[ArchitectureAssetEvidence] = []
        profile_created_at: datetime | None = profile.created_at if profile is not None else None

        if profile is not None:
            zone_rows = (
                self.db.execute(select(ArchitectureZone).where(ArchitectureZone.profile_id == profile.id))
                .scalars()
                .all()
            )
            zone_by_id = {row.id: row for row in zone_rows}
            zone_names = [row.zone_name for row in zone_rows if row.zone_name]
            zone_types = [row.zone_type for row in zone_rows if row.zone_type]

            asset_rows = (
                self.db.execute(select(ArchitectureAsset).where(ArchitectureAsset.zone_id.in_(list(zone_by_id.keys()))))
                .scalars()
                .all()
                if zone_by_id
                else []
            )
            asset_ids = [row.id for row in asset_rows]
            services_by_asset: dict[UUID, list[str]] = {}
            if asset_ids:
                service_rows = (
                    self.db.execute(
                        select(ArchitectureServiceEntity).where(ArchitectureServiceEntity.asset_id.in_(asset_ids))
                    )
                    .scalars()
                    .all()
                )
                for service in service_rows:
                    if service.asset_id not in services_by_asset:
                        services_by_asset[service.asset_id] = []
                    if service.service_name:
                        services_by_asset[service.asset_id].append(service.service_name)

            for asset in asset_rows:
                zone = zone_by_id.get(asset.zone_id)
                service_terms = services_by_asset.get(asset.id, [])
                if asset.exposed_services:
                    service_terms.extend([term for term in asset.exposed_services if term])
                assets.append(
                    ArchitectureAssetEvidence(
                        asset_id=asset.id,
                        zone_name=zone.zone_name if zone is not None else None,
                        zone_type=zone.zone_type if zone is not None else None,
                        asset_name=asset.asset_name,
                        asset_type=asset.asset_type,
                        vendor=asset.vendor,
                        product=asset.product,
                        cpe=asset.cpe,
                        criticality=(asset.criticality or "medium").lower(),
                        services=sorted({term.strip() for term in service_terms if term and term.strip()}),
                    )
                )

        semantic_similarity = self._get_semantic_similarity(
            article_point_id=article.qdrant_point_id,
            user_id=user_id,
        )

        article_text = self._build_article_text(article=article)
        payload = ScoringInput(
            article_id=article.id,
            user_id=user_id,
            article_text=article_text,
            article_point_id=article.qdrant_point_id,
            source_trust_level=source_trust_level,
            cves=cves,
            iocs=iocs,
            attack_techniques=attack_techniques,
            assets=assets,
            zone_names=zone_names,
            zone_types=zone_types,
            semantic_similarity=semantic_similarity,
        )
        return ScoringContext(
            payload=payload,
            article_updated_at=article.updated_at,
            profile_created_at=profile_created_at,
        )

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    def upsert_score(
        self,
        *,
        article_id: UUID,
        user_id: UUID,
        relevance_score: float,
        risk_score: float,
        severity_label: str,
        score_explanation: str,
        score_breakdown: dict,
        matches: list[dict],
    ) -> ThreatScore:
        score = self.get_score(article_id=article_id, user_id=user_id)
        if score is None:
            score = ThreatScore(
                article_id=article_id,
                user_id=user_id,
                relevance_score=relevance_score,
                risk_score=risk_score,
                severity_label=severity_label,
                score_explanation=score_explanation,
                score_breakdown=score_breakdown,
            )
            self.db.add(score)
            self.db.flush()
        else:
            score.relevance_score = relevance_score
            score.risk_score = risk_score
            score.severity_label = severity_label
            score.score_explanation = score_explanation
            score.score_breakdown = score_breakdown
            score.computed_at = datetime.now(UTC)
            self.db.add(score)
            self.db.execute(delete(ArchitectureMatch).where(ArchitectureMatch.score_id == score.id))
            self.db.flush()

        for match in matches:
            self.db.add(
                ArchitectureMatch(
                    score_id=score.id,
                    asset_id=match.get("asset_id"),
                    zone_name=match.get("zone_name"),
                    asset_name=match.get("asset_name"),
                    match_type=match["match_type"],
                    confidence=match["confidence"],
                    matched_text=match.get("matched_text"),
                )
            )

        self.db.commit()
        self.db.refresh(score)
        return score

    # ------------------------------------------------------------------
    # Batch helpers for workers
    # ------------------------------------------------------------------

    def list_profiled_user_ids(self) -> list[UUID]:
        rows = self.db.execute(select(ArchitectureProfile.user_id).order_by(ArchitectureProfile.created_at.desc())).all()
        deduped: list[UUID] = []
        seen: set[UUID] = set()
        for row in rows:
            user_id = row[0]
            if user_id in seen:
                continue
            seen.add(user_id)
            deduped.append(user_id)
        return deduped

    def list_scorable_article_ids(
        self,
        *,
        statuses: tuple[str, ...] = SCORABLE_ARTICLE_STATUSES,
        offset: int = 0,
        limit: int = 50,
    ) -> list[UUID]:
        rows = (
            self.db.execute(
                select(CtiArticle.id)
                .where(CtiArticle.status.in_(statuses))
                .order_by(CtiArticle.updated_at.desc())
                .offset(offset)
                .limit(limit)
            )
            .all()
        )
        return [row[0] for row in rows]

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _build_article_text(*, article: CtiArticle) -> str:
        parts = [
            article.title,
            article.canonical_summary,
            article.canonical_analysis_text,
            article.cleaned_content,
            article.raw_content,
        ]
        return "\n\n".join(part.strip() for part in parts if isinstance(part, str) and part.strip())

    @staticmethod
    def _extract_cpe_values(raw_cpe_matches: object) -> list[str]:
        values: list[str] = []

        def _capture(value: object) -> None:
            if isinstance(value, str):
                normalized = value.strip()
                if normalized:
                    values.append(normalized)

        if isinstance(raw_cpe_matches, dict):
            raw_cpe_matches = [raw_cpe_matches]

        if isinstance(raw_cpe_matches, list):
            for item in raw_cpe_matches:
                if isinstance(item, str):
                    _capture(item)
                    continue
                if not isinstance(item, dict):
                    continue
                _capture(item.get("criteria"))
                _capture(item.get("cpe23Uri"))
                _capture(item.get("cpe"))
                _capture(item.get("cpe_name"))
                nested = item.get("matches")
                if isinstance(nested, list):
                    for match in nested:
                        if not isinstance(match, dict):
                            continue
                        _capture(match.get("criteria"))
                        _capture(match.get("cpe23Uri"))
                        _capture(match.get("cpeName"))

        deduped: list[str] = []
        seen: set[str] = set()
        for value in values:
            key = value.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(value)
        return deduped

    def _get_semantic_similarity(self, *, article_point_id: str | None, user_id: UUID) -> float | None:
        if not article_point_id:
            return None

        try:
            article_points = qdrant_client.retrieve(
                collection_name=settings.cti_stage5_qdrant_collection,
                ids=[article_point_id],
                with_payload=False,
                with_vectors=True,
            )
        except (qdrant_exceptions.UnexpectedResponse, qdrant_exceptions.ResponseHandlingException):
            return None
        except Exception:  # noqa: BLE001
            return None

        if not article_points:
            return None

        vector = self._extract_vector(article_points[0])
        if not vector:
            return None

        try:
            search_result = qdrant_client.search(
                collection_name=f"arch_{user_id}",
                query_vector=vector,
                limit=1,
                with_payload=False,
            )
        except (qdrant_exceptions.UnexpectedResponse, qdrant_exceptions.ResponseHandlingException):
            return None
        except Exception:  # noqa: BLE001
            return None

        if not search_result:
            return None
        return float(search_result[0].score)

    @staticmethod
    def _extract_vector(record: object) -> list[float] | None:
        vector = getattr(record, "vector", None)
        if vector is None:
            return None
        if isinstance(vector, dict):
            first = next(iter(vector.values()), None)
            if isinstance(first, list):
                return [float(value) for value in first]
            return None
        if isinstance(vector, list):
            return [float(value) for value in vector]
        return None
