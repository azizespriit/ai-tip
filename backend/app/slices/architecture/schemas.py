"""Pydantic schemas for architecture slice."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


ZoneType = Literal["dmz", "internal", "cloud", "iot", "scada", "other"]
CanonicalAssetType = Literal[
    "server",
    "firewall",
    "WAF",
    "SIEM",
    "endpoint",
    "web_app",
    "api_gateway",
    "database",
    "cache",
    "message_queue",
    "object_storage",
    "container_platform",
    "VPN",
    "AD",
    "IAM",
    "IDS_IPS",
    "proxy",
    "LB",
    "bastion",
    "mail_gateway",
]
ArchitectureStatus = Literal[
    "uploaded",
    "extracting",
    "analyzing",
    "embedding",
    "completed",
    "completed_partial",
    "failed",
]


class CanonicalZone(BaseModel):
    id: str
    name: str = Field(min_length=1, max_length=255)
    zone_type: ZoneType
    description: str | None = None
    evidence: list[str] = Field(default_factory=list)


class CanonicalAsset(BaseModel):
    id: str
    zone_id: str
    name: str = Field(min_length=1, max_length=255)
    asset_type: CanonicalAssetType
    vendor: str | None = None
    product: str | None = None
    version: str | None = None
    criticality: Literal["critical", "high", "medium", "low"] = "medium"
    evidence: list[str] = Field(default_factory=list)


class CanonicalService(BaseModel):
    id: str
    asset_id: str
    service_name: str = Field(min_length=1, max_length=255)
    protocol: Literal["TCP", "UDP"] | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    is_exposed: bool = False
    evidence: list[str] = Field(default_factory=list)


class CanonicalArchitectureProfile(BaseModel):
    organization_name: str | None = None
    architecture_summary: str | None = None
    technologies: list[str] = Field(default_factory=list)
    security_controls: list[str] = Field(default_factory=list)
    network_segmentation_notes: str | None = None
    zones: list[CanonicalZone] = Field(default_factory=list)
    assets: list[CanonicalAsset] = Field(default_factory=list)
    services: list[CanonicalService] = Field(default_factory=list)


class UploadResponse(BaseModel):
    document_id: UUID
    status: ArchitectureStatus
    stage: str
    progress_percent: int


class StatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: UUID
    status: ArchitectureStatus
    stage: str
    progress_percent: int
    profile_available: bool
    chunks_embedded: bool
    warnings_count: int
    warning_summary: str | None = None
    error_summary: str | None = None
    document_class: str | None = None
    document_class_confidence: float | None = None
    file_size_bytes: int = 0
    mime_type: str = "unknown"
    original_filename: str = ""
    updated_at: datetime
    created_at: datetime


class ProfileResponse(BaseModel):
    document_id: UUID
    status: ArchitectureStatus
    profile: CanonicalArchitectureProfile


class DeleteResponse(BaseModel):
    message: str


class RetryResponse(BaseModel):
    document_id: UUID
    status: ArchitectureStatus
    stage: str
    progress_percent: int


class ArchitectureTemplateResponse(BaseModel):
    name: str
    version: str
    suggested_filename: str
    mime_type: str
    description: str
    checklist: list[str] = Field(default_factory=list)
    content: str
