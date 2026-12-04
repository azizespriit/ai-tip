"""Source schemas for CTI Stage-1 management."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    source_type: str = Field(pattern="^(rss|api|manual)$")
    api_subtype: str | None = Field(default=None, pattern="^(kev|epss)$")
    url: str = Field(min_length=4, max_length=1024)
    trust_level: str = Field(default="medium", pattern="^(high|medium|low)$")
    fetch_interval: int = Field(default=3600, ge=60)
    is_active: bool = True
    is_cti_source: bool = True

    @model_validator(mode="after")
    def _validate_api_subtype(self):
        if self.source_type == "api" and self.api_subtype is None:
            raise ValueError("api_subtype is required when source_type='api'")
        if self.source_type != "api" and self.api_subtype is not None:
            raise ValueError("api_subtype is allowed only when source_type='api'")
        return self


class SourceUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    source_type: str | None = Field(default=None, pattern="^(rss|api|manual)$")
    api_subtype: str | None = Field(default=None, pattern="^(kev|epss)$")
    url: str | None = Field(default=None, min_length=4, max_length=1024)
    trust_level: str | None = Field(default=None, pattern="^(high|medium|low)$")
    fetch_interval: int | None = Field(default=None, ge=60)
    is_active: bool | None = None
    is_cti_source: bool | None = None

    @model_validator(mode="after")
    def _validate_partial_api_subtype(self):
        if self.source_type is not None and self.source_type != "api" and self.api_subtype is not None:
            raise ValueError("api_subtype is allowed only when source_type='api'")
        return self


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    source_type: str
    api_subtype: str | None
    url: str
    trust_level: str
    fetch_interval: int
    is_active: bool
    is_cti_source: bool
    last_fetched_at: datetime | None
    created_at: datetime
    updated_at: datetime


class SourceListResponse(BaseModel):
    items: list[SourceResponse]
