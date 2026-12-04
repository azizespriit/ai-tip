"""Pydantic schemas for auth slice."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.slices.auth.schema.constants import BEARER_TOKEN_TYPE, ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER

RoleType = Literal[ROLE_ADMIN, ROLE_ANALYST, ROLE_VIEWER]
RegisterRoleType = Literal[ROLE_ANALYST, ROLE_VIEWER]


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    role: RegisterRoleType = ROLE_VIEWER

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        lowered = value.strip().lower()
        if "@" not in lowered or lowered.startswith("@") or lowered.endswith("@"):
            raise ValueError("email must be valid")
        return lowered

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().lower()
        return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: RoleType
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: Literal[BEARER_TOKEN_TYPE] = BEARER_TOKEN_TYPE
    expires_in: int


class LoginResponse(AuthTokenResponse):
    user: UserResponse


class RegisterResponse(BaseModel):
    user: UserResponse


class MeResponse(BaseModel):
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class UserAdminPatchRequest(BaseModel):
    role: RoleType | None = None
    is_active: bool | None = None


class UserListResponse(BaseModel):
    users: list[UserResponse]


class UserBulkDeleteRequest(BaseModel):
    user_ids: list[UUID] = Field(min_length=1, max_length=500)

    @field_validator("user_ids")
    @classmethod
    def dedupe_user_ids(cls, value: list[UUID]) -> list[UUID]:
        deduped = list(dict.fromkeys(value))
        if not deduped:
            raise ValueError("user_ids must contain at least one id")
        return deduped


class UserBulkActionResponse(BaseModel):
    requested: int
    processed: int
    skipped: int
    message: str


class ErrorResponse(BaseModel):
    detail: str
    error_code: str
    request_id: str
    timestamp: str
