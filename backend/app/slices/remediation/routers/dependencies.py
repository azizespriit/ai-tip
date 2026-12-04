"""FastAPI dependency injection for the remediation slice."""

from __future__ import annotations

from fastapi import Depends

from app.slices.chatbot.infrastructure.ollama_client import OllamaClient, get_ollama_client
from app.slices.remediation.services import RemediationGenerationService


async def get_remediation_service(
    client: OllamaClient = Depends(get_ollama_client),
) -> RemediationGenerationService:
    return RemediationGenerationService(client)
