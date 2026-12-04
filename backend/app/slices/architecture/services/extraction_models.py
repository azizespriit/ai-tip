"""Pydantic models for staged extraction payloads."""

from __future__ import annotations

from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, field_validator


class ClassificationResult(BaseModel):
    document_type: Literal["structured", "semi_structured", "unstructured"]
    confidence: float = Field(ge=0.0, le=1.0)
    signals: list[str] = Field(default_factory=list)


class CandidateZone(BaseModel):
    zone_key: str | None = None
    name: str = Field(min_length=1, max_length=255)
    zone_type: Literal["dmz", "internal", "cloud", "iot", "scada", "other"] = Field(
        validation_alias=AliasChoices("zone_type", "type")
    )
    description: str | None = None
    evidence: list[str] = Field(default_factory=list)

    @field_validator("zone_key", mode="before")
    @classmethod
    def _normalize_zone_key(cls, value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @field_validator("zone_type", mode="before")
    @classmethod
    def _normalize_zone_type(cls, value: object) -> str:
        text = str(value or "").strip().lower()
        if text in {"dmz", "internal", "cloud", "iot", "scada", "other"}:
            return text
        return "other"

    @field_validator("evidence", mode="before")
    @classmethod
    def _normalize_evidence(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            return [text] if text else []
        if isinstance(value, list):
            normalized: list[str] = []
            for item in value:
                text = str(item).strip()
                if text:
                    normalized.append(text)
            return normalized
        text = str(value).strip()
        return [text] if text else []


class CandidateZoneResult(BaseModel):
    zones: list[CandidateZone] = Field(default_factory=list)


class ClassifyAndZonesResult(BaseModel):
    """Combined output from the merged classify + zone extraction prompt."""
    classification: ClassificationResult
    zones: list[CandidateZone] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    security_controls: list[str] = Field(default_factory=list)
    network_segmentation_notes: str | None = None
    organization_name: str | None = None


class ZoneServiceResult(BaseModel):
    service_name: str = Field(validation_alias=AliasChoices("service_name", "name"), min_length=1, max_length=255)
    protocol: str | None = None
    port: int | str | None = None
    is_exposed: bool = False
    evidence: list[str] = Field(default_factory=list)

    @field_validator("evidence", mode="before")
    @classmethod
    def _normalize_service_evidence(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            return [text] if text else []
        if isinstance(value, list):
            normalized: list[str] = []
            for item in value:
                text = str(item).strip()
                if text:
                    normalized.append(text)
            return normalized
        text = str(value).strip()
        return [text] if text else []


class ZoneAssetResult(BaseModel):
    asset_key: str | None = None
    name: str = Field(min_length=1, max_length=255)
    asset_type: str
    vendor: str | None = None
    product: str | None = None
    version: str | None = None
    criticality: str | None = None
    evidence: list[str] = Field(default_factory=list)
    services: list[ZoneServiceResult] = Field(default_factory=list)

    @field_validator("evidence", mode="before")
    @classmethod
    def _normalize_asset_evidence(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            return [text] if text else []
        if isinstance(value, list):
            normalized: list[str] = []
            for item in value:
                text = str(item).strip()
                if text:
                    normalized.append(text)
            return normalized
        text = str(value).strip()
        return [text] if text else []


class ZoneAssetsResult(BaseModel):
    zone_key: str = Field(min_length=1)
    assets: list[ZoneAssetResult] = Field(default_factory=list)
