"""API router for auth slice."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.config import settings
from app.slices.auth.routers.dependencies import get_auth_service, get_current_user, require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN
from app.slices.auth.schema.schemas import (
	AuthTokenResponse,
	LoginRequest,
	LoginResponse,
	MeResponse,
	MessageResponse,
	RegisterRequest,
	RegisterResponse,
	UserBulkActionResponse,
	UserBulkDeleteRequest,
	UserAdminPatchRequest,
	UserListResponse,
	UserResponse,
)
from app.slices.auth.services.cookie_helpers import clear_auth_cookies, set_auth_cookies
from app.slices.auth.services.security_errors import RefreshTokenMissingError
from app.slices.auth.services.service import AuthService
from app.slices.auth.services.token_helpers import get_client_ip

router = APIRouter(prefix=f"{settings.api_prefix}/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, service: AuthService = Depends(get_auth_service)) -> RegisterResponse:
	user = await service.register(payload)
	return RegisterResponse(user=UserResponse.model_validate(user))


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, request: Request, response: Response, service: AuthService = Depends(get_auth_service)) -> LoginResponse:
	result = await service.login(payload, client_ip=get_client_ip(request))
	set_auth_cookies(
		response,
		refresh_token=result.refresh_token,
		csrf_token=result.csrf_token,
		refresh_expires_at=result.refresh_expires_at,
	)
	expires_in = int((result.access_expires_at - datetime.now(UTC)).total_seconds())
	return LoginResponse(
		access_token=result.access_token,
		expires_in=max(expires_in, 0),
		user=UserResponse.model_validate(result.user),
	)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(request: Request, response: Response, service: AuthService = Depends(get_auth_service)) -> AuthTokenResponse:
	refresh_token = request.cookies.get(settings.auth_refresh_cookie_name)
	if not refresh_token:
		raise RefreshTokenMissingError()

	csrf_cookie = request.cookies.get(settings.auth_csrf_cookie_name)
	csrf_header = request.headers.get(settings.csrf_header_name)
	result = await service.refresh(
		refresh_token=refresh_token,
		csrf_cookie=csrf_cookie,
		csrf_header=csrf_header,
	)
	set_auth_cookies(
		response,
		refresh_token=result.refresh_token,
		csrf_token=result.csrf_token,
		refresh_expires_at=result.refresh_expires_at,
	)
	expires_in = int((result.access_expires_at - datetime.now(UTC)).total_seconds())
	return AuthTokenResponse(access_token=result.access_token, expires_in=max(expires_in, 0))


@router.post("/logout", response_model=MessageResponse)
async def logout(
	request: Request,
	response: Response,
	current_user=Depends(get_current_user),
	service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
	refresh_token = request.cookies.get(settings.auth_refresh_cookie_name)
	await service.logout(user_id=current_user.id, refresh_token=refresh_token)
	clear_auth_cookies(response)
	return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=MeResponse)
async def me(current_user=Depends(get_current_user)) -> MeResponse:
	return MeResponse(user=UserResponse.model_validate(current_user))


@router.get("/users", response_model=UserListResponse)
async def list_users(
	_admin=Depends(require_roles(ROLE_ADMIN)),
	service: AuthService = Depends(get_auth_service),
) -> UserListResponse:
	users = await service.list_users()
	return UserListResponse(users=[UserResponse.model_validate(user) for user in users])


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
	user_id: UUID,
	payload: UserAdminPatchRequest,
	_admin=Depends(require_roles(ROLE_ADMIN)),
	service: AuthService = Depends(get_auth_service),
) -> UserResponse:
	user = await service.update_user(user_id, payload)
	return UserResponse.model_validate(user)


@router.delete("/users/{user_id}", response_model=MessageResponse)
async def delete_user(
	user_id: UUID,
	admin_user=Depends(require_roles(ROLE_ADMIN)),
	service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
	await service.delete_user(user_id=user_id, actor_user_id=admin_user.id)
	return MessageResponse(message="User deleted successfully")


@router.post("/users/bulk-delete", response_model=UserBulkActionResponse)
async def bulk_delete_users(
	payload: UserBulkDeleteRequest,
	admin_user=Depends(require_roles(ROLE_ADMIN)),
	service: AuthService = Depends(get_auth_service),
) -> UserBulkActionResponse:
	requested, processed, skipped = await service.bulk_delete_users(
		user_ids=payload.user_ids,
		actor_user_id=admin_user.id,
	)
	return UserBulkActionResponse(
		requested=requested,
		processed=processed,
		skipped=skipped,
		message=f"Bulk deletion finished: {processed} processed, {skipped} skipped.",
	)
