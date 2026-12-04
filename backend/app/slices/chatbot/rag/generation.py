"""LLM answer generation service with typed failures."""

from __future__ import annotations

from typing import AsyncIterator

from app.slices.chatbot.constants import RUNTIME
from app.slices.chatbot.infrastructure import OllamaClient


class AnswerGenerationService:
    def __init__(self, client: OllamaClient) -> None:
        self.client = client

    async def generate_text(
        self,
        *,
        prompt: str,
        temperature: float,
        max_tokens: int,
        think: bool = False,
    ) -> str:
        return await self.client.generate_text(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            think=think,
        )

    async def stream_answer(self, *, prompt: str) -> AsyncIterator[str]:
        async for token in self.client.stream_text(
            prompt=prompt,
            max_tokens=RUNTIME.generation_max_tokens,
        ):
            yield token
