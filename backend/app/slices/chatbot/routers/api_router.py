"""API endpoints for chatbot vertical slice."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import StreamingResponse

from app.core.common.exceptions import ValidationAppError
from app.core.config import settings
from app.slices.auth.routers.dependencies import require_roles
from app.slices.auth.schema.constants import ROLE_ADMIN, ROLE_ANALYST
from app.slices.chatbot.dependencies import get_chatbot_service
from app.slices.chatbot.schemas import (
    ChatMessageListResponse,
    ChatSessionListResponse,
    ChatSessionResponse,
    CreateSessionRequest,
    DeleteSessionResponse,
    SendMessageRequest,
)
from app.slices.chatbot.service import ChatbotService
from app.slices.chatbot.streaming import sse_streaming_response


router = APIRouter(prefix=f"{settings.api_prefix}/chat", tags=["chatbot"])


@router.post(
    "/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED
)
async def create_chat_session(
    payload: CreateSessionRequest,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> ChatSessionResponse:
    return await service.create_session(user_id=current_user.id, payload=payload)


@router.get("/sessions", response_model=ChatSessionListResponse)
async def list_chat_sessions(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> ChatSessionListResponse:
    return await service.list_sessions(
        user_id=current_user.id, page=page, per_page=per_page
    )


@router.post("/sessions/{session_id}/messages", response_class=StreamingResponse)
async def send_chat_message(
    session_id: UUID,
    payload: SendMessageRequest,
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> StreamingResponse:
    if idempotency_key and not payload.idempotency_key:
        if len(idempotency_key) < 8 or len(idempotency_key) > 128:
            raise ValidationAppError(
                detail="X-Idempotency-Key must be between 8 and 128 characters",
                error_code="CHAT_INVALID_IDEMPOTENCY_KEY",
            )
        payload.idempotency_key = idempotency_key
    stream = await service.stream_session_message(
        user_id=current_user.id,
        session_id=session_id,
        payload=payload,
    )
    return sse_streaming_response(stream)


@router.get("/sessions/{session_id}/messages", response_model=ChatMessageListResponse)
async def list_chat_messages(
    session_id: UUID,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> ChatMessageListResponse:
    return await service.list_messages(
        user_id=current_user.id,
        session_id=session_id,
        page=page,
        per_page=per_page,
    )


@router.delete("/sessions/{session_id}", response_model=DeleteSessionResponse)
async def delete_chat_session(
    session_id: UUID,
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> DeleteSessionResponse:
    return await service.delete_session(user_id=current_user.id, session_id=session_id)


@router.get("/health")
async def chatbot_dependency_health(
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> dict:
    _ = current_user
    checks = await service.dependency_health()
    overall = "healthy" if all(value == "healthy" for value in checks.values()) else "unhealthy"
    return {"status": overall, "checks": checks}


@router.get("/telemetry")
async def chatbot_telemetry_snapshot(
    current_user=Depends(require_roles(ROLE_ADMIN, ROLE_ANALYST)),
    service: ChatbotService = Depends(get_chatbot_service),
) -> dict:
    _ = current_user
    return {"metrics": service.telemetry_snapshot()}
