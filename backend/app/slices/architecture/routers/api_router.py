"""API router contract for architecture slice."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.config import settings
from app.slices.architecture.dependencies import get_architecture_service
from app.slices.architecture.schemas import (
    ArchitectureTemplateResponse,
    DeleteResponse,
    ProfileResponse,
    RetryResponse,
    StatusResponse,
    UploadResponse,
)
from app.slices.architecture.service import ArchitectureService
from app.slices.auth.routers.dependencies import get_current_user


router = APIRouter(prefix=f"{settings.api_prefix}/architecture", tags=["architecture"])


@router.post("/upload", response_model=UploadResponse)
async def upload_architecture_document(
	file: UploadFile = File(...),
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> UploadResponse:
	return await service.upload_document(user_id=current_user.id, upload=file)


@router.get("/template", response_model=ArchitectureTemplateResponse)
async def get_architecture_template(
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> ArchitectureTemplateResponse:
	return await service.get_template()


@router.get("/status/{document_id}", response_model=StatusResponse)
async def get_architecture_status(
	document_id: UUID,
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> StatusResponse:
	return await service.get_status(user_id=current_user.id, document_id=document_id)


@router.get("/profile/{document_id}", response_model=ProfileResponse)
async def get_architecture_profile(
	document_id: UUID,
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> ProfileResponse:
	return await service.get_profile(user_id=current_user.id, document_id=document_id)


@router.post("/retry/{document_id}", response_model=RetryResponse)
async def retry_architecture_processing(
	document_id: UUID,
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> RetryResponse:
	return await service.retry_document(user_id=current_user.id, document_id=document_id)


@router.delete("/{document_id}", response_model=DeleteResponse)
async def delete_architecture_document(
	document_id: UUID,
	current_user=Depends(get_current_user),
	service: ArchitectureService = Depends(get_architecture_service),
) -> DeleteResponse:
	return await service.delete_document(user_id=current_user.id, document_id=document_id)
