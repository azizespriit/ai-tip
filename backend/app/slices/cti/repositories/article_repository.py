"""Repository for CTI articles."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.slices.cti.models import CtiArticle


class ArticleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_article_by_id(self, article_id: UUID) -> CtiArticle | None:
        stmt = select(CtiArticle).where(CtiArticle.id == article_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_article_by_canonical_url(self, canonical_url: str) -> CtiArticle | None:
        stmt = select(CtiArticle).where(CtiArticle.canonical_url == canonical_url)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_article_by_content_hash(self, content_hash: str) -> CtiArticle | None:
        stmt = select(CtiArticle).where(CtiArticle.content_hash == content_hash)
        return self.db.execute(stmt).scalar_one_or_none()

    def create_raw_article(
        self,
        *,
        source_id: UUID,
        source_item_id: str | None,
        title: str,
        raw_url: str,
        canonical_url: str,
        summary: str | None,
        raw_content: str | None,
        published_at: datetime | None,
        fetched_at: datetime,
    ) -> CtiArticle:
        combined_raw_content = raw_content or summary or ""
        article = CtiArticle(
            source_id=source_id,
            source_item_id=source_item_id,
            title=title,
            url=raw_url,
            canonical_url=canonical_url,
            raw_content=combined_raw_content,
            published_at=published_at,
            fetched_at=fetched_at,
            status="raw",
        )
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def list_articles(self) -> list[CtiArticle]:
        stmt = select(CtiArticle).order_by(CtiArticle.fetched_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def update_clean_result(
        self,
        article: CtiArticle,
        *,
        cleaned_content: str | None,
        content_hash: str | None,
        language: str | None,
        language_confidence: float | None = None,
        word_count: int | None,
        paragraph_count: int | None,
        content_kind: str | None,
        is_probably_truncated: bool | None,
        cti_keyword_density: float | None,
        quality_composite_score: float | None = None,
        usability_decision: str | None,
        clean_error: str | None,
        rejection_reason: str | None = None,
        degradation_reasons: list | None = None,
        extraction_method: str | None = None,
        cleaner_provenance: dict | None,
        status: str,
    ) -> CtiArticle:
        article.cleaned_content = cleaned_content
        article.content_hash = content_hash
        article.language = language
        article.language_confidence = language_confidence
        article.word_count = word_count
        article.paragraph_count = paragraph_count
        article.content_kind = content_kind
        article.is_probably_truncated = is_probably_truncated
        article.cti_keyword_density = cti_keyword_density
        article.quality_composite_score = quality_composite_score
        article.usability_decision = usability_decision
        article.clean_error = clean_error
        article.rejection_reason = rejection_reason
        article.degradation_reasons = degradation_reasons
        article.extraction_method = extraction_method
        article.cleaner_provenance = cleaner_provenance
        article.status = status
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def mark_clean_failed(self, article: CtiArticle, *, clean_error: str) -> CtiArticle:
        article.status = "failed"
        article.clean_error = clean_error
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def mark_extracted(self, article: CtiArticle, *, commit: bool = True) -> CtiArticle:
        article.status = "extracted"
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_extract_failed(self, article: CtiArticle, *, error_message: str, commit: bool = True) -> CtiArticle:
        article.status = "failed"
        article.clean_error = error_message
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_enriched(self, article: CtiArticle, *, commit: bool = True) -> CtiArticle:
        article.status = "enriched"
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_enrich_failed(self, article: CtiArticle, *, error_message: str, commit: bool = True) -> CtiArticle:
        article.status = "failed"
        article.clean_error = error_message
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_embedded(
        self,
        article: CtiArticle,
        *,
        qdrant_point_id: str,
        embedding_model: str | None = None,
        embedding_text_hash: str | None = None,
        embedding_text_version: str | None = None,
        vector_dimension: int | None = None,
        last_indexed_at: datetime | None = None,
        commit: bool = True,
    ) -> CtiArticle:
        article.status = "embedded"
        article.qdrant_point_id = qdrant_point_id
        article.embed_error = None
        if embedding_model is not None:
            article.embedding_model = embedding_model
        if embedding_text_hash is not None:
            article.embedding_text_hash = embedding_text_hash
        if embedding_text_version is not None:
            article.embedding_text_version = embedding_text_version
        if vector_dimension is not None:
            article.vector_dimension = vector_dimension
        if last_indexed_at is not None:
            article.last_indexed_at = last_indexed_at
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_embed_failed(self, article: CtiArticle, *, error_message: str, commit: bool = True) -> CtiArticle:
        article.status = "failed"
        article.embed_error = error_message
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_embed_deferred(self, article: CtiArticle, *, error_message: str, commit: bool = True) -> CtiArticle:
        if article.status != "embedded":
            article.status = "enriched"
        article.embed_error = error_message
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        if commit:
            self.db.commit()
            self.db.refresh(article)
        else:
            self.db.flush()
        return article

    def mark_updated(self, article: CtiArticle) -> None:
        article.updated_at = datetime.now(UTC)
        self.db.add(article)
        self.db.commit()
