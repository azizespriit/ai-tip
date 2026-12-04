"""Article query response schemas."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ArticleListItemResponse(BaseModel):
    id: UUID
    source_id: UUID
    source_name: str | None
    source_type: str | None
    source_trust_level: str | None
    title: str
    url: str
    published_at: datetime | None
    status: str
    severity_label: str | None
    risk_score: float | None
    score_computed_at: datetime | None
    ioc_count: int
    threat_entity_count: int
    cve_count: int
    tag_count: int
    technique_count: int
    language: str | None
    word_count: int | None
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime


class ArticleListResponse(BaseModel):
    items: list[ArticleListItemResponse]
    total: int
    page: int
    page_size: int
    pages: int


class ArticleTagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    label: str
    score: float
    classification_model: str


class AttackTechniqueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    technique_id: str
    technique_name: str | None
    matched_keyword: str | None
    mapping_method: str | None = None
    evidence_span: str | None = None
    confidence: float | None = None


class IOCItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ioc_type: str
    value: str
    context: str | None
    extraction_method: str
    confidence: float | None
    is_whitelisted: bool
    first_seen_at: datetime
    last_seen_at: datetime


class ThreatEntityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: UUID
    entity_type: str
    value: str
    confidence: float
    extraction_model: str
    model_version: str | None = None


class CVEItemResponse(BaseModel):
    id: UUID
    cve_id: str
    description: str | None
    cvss_base_score: float | None
    cvss_severity: str | None
    epss_score: float | None
    epss_percentile: float | None
    in_kev: bool
    kev_date_added: date | None


class ArticleDetailResponse(BaseModel):
    id: UUID
    source_id: UUID
    title: str
    url: str
    cleaned_content: str | None
    published_at: datetime | None
    status: str
    language: str | None
    word_count: int | None
    tags: list[ArticleTagResponse]
    attack_techniques: list[AttackTechniqueResponse]
    iocs: list[IOCItemResponse]
    threat_entities: list[ThreatEntityResponse]
    cves: list[CVEItemResponse]
    created_at: datetime
    updated_at: datetime


class ArticleSummaryResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    article_id: UUID
    summary: str
    model_name: str | None
    generated_at: datetime | None
