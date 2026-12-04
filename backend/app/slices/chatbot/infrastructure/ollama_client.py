"""Shared high-concurrency Ollama client with retries and streaming."""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

import httpx
import structlog

from app.core.common.exceptions import DependencyUnavailableError
from app.core.config import settings
from app.slices.chatbot.constants import RUNTIME

logger = structlog.get_logger(__name__)


class OllamaClient:
    def __init__(self) -> None:
        limits = httpx.Limits(
            max_connections=RUNTIME.http_max_connections,
            max_keepalive_connections=RUNTIME.http_keepalive_connections,
        )
        base_timeout = settings.ollama_timeout_seconds
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=10.0,
                read=float(base_timeout),
                write=30.0,
                pool=10.0,
            ),
            limits=limits,
        )
        # Streaming generation gets a much longer read timeout because
        # Ollama can take a while to start emitting the first token for
        # large prompts.
        self._stream_timeout = httpx.Timeout(
            connect=10.0,
            read=max(float(base_timeout) * 2.5, 300.0),
            write=30.0,
            pool=10.0,
        )
        self._semaphore = asyncio.Semaphore(RUNTIME.generation_concurrency)

    async def close(self) -> None:
        await self._client.aclose()

    async def generate_text(
        self,
        *,
        prompt: str,
        temperature: float,
        max_tokens: int,
        model: str | None = None,
        think: bool = False,
    ) -> str:
        payload = {
            "model": model or settings.ollama_model,
            "prompt": prompt,
            "stream": False,
            "think": think,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": settings.ollama_num_ctx,
            },
        }
        if settings.release_after_inference:
            payload["keep_alive"] = 0
        body = await self._post_with_retry(payload)
        value = body.get("response")
        return value.strip() if isinstance(value, str) else ""

    async def stream_text(
        self,
        *,
        prompt: str,
        max_tokens: int,
        temperature: float | None = None,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        payload = {
            "model": model or settings.ollama_model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": settings.llm_temperature if temperature is None else temperature,
                "num_predict": max_tokens,
                "num_ctx": settings.ollama_num_ctx,
            },
        }
        if settings.release_after_inference:
            payload["keep_alive"] = 0
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"

        async with self._semaphore:
            try:
                async with self._client.stream(
                    "POST", url, json=payload, timeout=self._stream_timeout,
                ) as response:
                    if response.status_code != 200:
                        raise DependencyUnavailableError(detail="LLM service unavailable. Try again later.")

                    async for line in response.aiter_lines():
                        payload_line = line.strip()
                        if not payload_line:
                            continue
                        try:
                            data = json.loads(payload_line)
                        except json.JSONDecodeError:
                            continue

                        token = data.get("response")
                        if isinstance(token, str) and token:
                            yield token

                        if data.get("done") is True:
                            break
            except DependencyUnavailableError:
                raise
            except httpx.HTTPError as exc:
                logger.warning("ollama_stream_http_error", error=str(exc))
                raise DependencyUnavailableError(detail="LLM service unavailable. Try again later.") from exc

    async def _post_with_retry(self, payload: dict) -> dict:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
        delay = RUNTIME.request_retry_backoff_seconds
        last_error: Exception | None = None

        async with self._semaphore:
            for attempt in range(RUNTIME.request_retries + 1):
                try:
                    response = await self._client.post(url, json=payload)
                    if response.status_code == 200:
                        return response.json()
                    last_error = DependencyUnavailableError(
                        detail=f"LLM service unavailable. status={response.status_code}"
                    )
                except httpx.HTTPError as exc:
                    last_error = exc
                    logger.warning(
                        "ollama_generate_http_error",
                        attempt=attempt + 1,
                        retries=RUNTIME.request_retries + 1,
                        error=str(exc),
                    )

                if attempt < RUNTIME.request_retries:
                    await asyncio.sleep(delay)
                    delay *= 1.8

        raise DependencyUnavailableError(detail="LLM service unavailable. Try again later.") from last_error


_OLLAMA_CLIENT: OllamaClient | None = None
_OLLAMA_LOCK: asyncio.Lock | None = None


async def get_ollama_client() -> OllamaClient:
    global _OLLAMA_CLIENT, _OLLAMA_LOCK
    if _OLLAMA_LOCK is None:
        _OLLAMA_LOCK = asyncio.Lock()
    if _OLLAMA_CLIENT is None:
        async with _OLLAMA_LOCK:
            if _OLLAMA_CLIENT is None:
                _OLLAMA_CLIENT = OllamaClient()
    return _OLLAMA_CLIENT


async def close_ollama_client() -> None:
    global _OLLAMA_CLIENT
    if _OLLAMA_CLIENT is None:
        return
    await _OLLAMA_CLIENT.close()
    _OLLAMA_CLIENT = None
