"""Qwen/Ollama JSON call + malformed JSON recovery."""

from __future__ import annotations

from collections.abc import Iterator
import json
import re
import time

import requests

from app.core.config import settings
from app.slices.architecture.constants import LLM_RETRIES, MAX_JSON_REPAIR_ATTEMPTS
from app.slices.architecture.services.extraction_constants import DEFAULT_QWEN_EXTRACTION_MODEL, PROMPT_REPAIR_SUFFIX

_OLLAMA_AVAILABLE_MODELS_CACHE: set[str] | None = None
CONNECT_TIMEOUT_SECONDS = 5
MAX_READ_TIMEOUT_SECONDS = 300


def call_qwen_json(stage_name: str, prompt: str, *, retries: int, extra_timeout: int = 0) -> tuple[dict | None, list[str]]:
    warnings: list[str] = []
    capped_retries = max(1, min(retries, LLM_RETRIES))
    temperature = max(0.0, min(settings.llm_temperature, 0.2))
    model_candidates = build_model_candidates()
    read_timeout = max(60, min(settings.ollama_timeout_seconds + extra_timeout, MAX_READ_TIMEOUT_SECONDS))
    request_timeout = (CONNECT_TIMEOUT_SECONDS, read_timeout)

    for attempt in range(1, capped_retries + 1):
        current_prompt = prompt if attempt == 1 else f"{prompt}\n\n{PROMPT_REPAIR_SUFFIX}"
        attempt_warnings: list[str] = []
        for endpoint_kind, endpoint_url, payload in build_ollama_requests(
            prompt=current_prompt,
            temperature=temperature,
            model_candidates=model_candidates,
        ):
            try:
                response = requests.post(
                    endpoint_url,
                    json=payload,
                    timeout=request_timeout,
                )
            except requests.RequestException as exc:
                attempt_warnings.append(
                    f"{stage_name} attempt {attempt}: Ollama {endpoint_kind} request failed ({exc})"
                )
                if isinstance(exc, requests.Timeout):
                    # If one endpoint timed out, jumping to the next endpoint often doubles latency with no gain.
                    # Retry on next attempt instead.
                    break
                continue

            if response.status_code >= 400:
                detail = extract_error_detail(response)
                attempt_warnings.append(
                    f"{stage_name} attempt {attempt}: Ollama {endpoint_kind} failed "
                    f"({response.status_code} {detail})"
                )
                continue

            try:
                body = response.json()
            except ValueError as exc:
                attempt_warnings.append(
                    f"{stage_name} attempt {attempt}: invalid Ollama JSON body for {endpoint_kind} ({exc})"
                )
                continue

            candidate = extract_response_candidate(endpoint_kind, body)
            parsed = parse_json_object(candidate)
            if parsed is not None:
                return parsed, warnings
            attempt_warnings.append(f"{stage_name} attempt {attempt}: unable to parse JSON response")

        warnings.extend(compact_attempt_warnings(attempt_warnings))

        if attempt < capped_retries:
            time.sleep(min(2**(attempt - 1), 2) + (attempt * 0.05))

    return None, warnings


def build_model_candidates() -> list[str]:
    preferred = settings.ollama_model.strip()
    candidates = [preferred, DEFAULT_QWEN_EXTRACTION_MODEL]
    deduped: list[str] = []
    for item in candidates:
        cleaned = item.strip()
        if cleaned and cleaned not in deduped:
            deduped.append(cleaned)
    if not deduped:
        deduped = [DEFAULT_QWEN_EXTRACTION_MODEL]

    available = get_ollama_available_models()
    if not available:
        return deduped[:2]

    resolved: list[str] = []
    for candidate in deduped:
        if candidate in available and candidate not in resolved:
            resolved.append(candidate)
            continue
        if candidate.endswith("-instruct"):
            base_candidate = candidate[: -len("-instruct")]
            if base_candidate in available and base_candidate not in resolved:
                resolved.append(base_candidate)

    if resolved:
        return resolved[:2]

    for fallback in (DEFAULT_QWEN_EXTRACTION_MODEL, "qwen3:4b"):
        if fallback in available and fallback not in resolved:
            resolved.append(fallback)
    if resolved:
        return resolved[:2]

    qwen_candidates = sorted(model_name for model_name in available if model_name.startswith("qwen"))
    if qwen_candidates:
        return [qwen_candidates[0]]
    return deduped[:2]


def get_ollama_available_models() -> set[str] | None:
    global _OLLAMA_AVAILABLE_MODELS_CACHE
    if _OLLAMA_AVAILABLE_MODELS_CACHE is not None:
        return _OLLAMA_AVAILABLE_MODELS_CACHE

    try:
        response = requests.get(
            f"{settings.ollama_base_url.rstrip('/')}/api/tags",
            timeout=min(settings.ollama_timeout_seconds, 5),
        )
        response.raise_for_status()
        body = response.json()
    except Exception:  # noqa: BLE001
        return None

    models_field = body.get("models")
    if not isinstance(models_field, list):
        return None

    names: set[str] = set()
    for item in models_field:
        if not isinstance(item, dict):
            continue
        for key in ("name", "model"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                names.add(value.strip())

    if names:
        _OLLAMA_AVAILABLE_MODELS_CACHE = names
    return _OLLAMA_AVAILABLE_MODELS_CACHE


def build_ollama_requests(
    *,
    prompt: str,
    temperature: float,
    model_candidates: list[str],
) -> Iterator[tuple[str, str, dict]]:
    base_url = settings.ollama_base_url.rstrip("/")
    for model_name in model_candidates:
        common = {
            "model": model_name,
            "stream": False,
            "options": {"temperature": temperature, "num_ctx": settings.ollama_num_ctx},
        }
        if settings.release_after_inference:
            common["keep_alive"] = 0

        generate_payload = {
            **common,
            "prompt": prompt,
            "format": "json",
        }
        yield "generate", f"{base_url}/api/generate", generate_payload

        chat_payload = {
            **common,
            "messages": [{"role": "user", "content": prompt}],
            "format": "json",
        }
        yield "chat", f"{base_url}/api/chat", chat_payload


def extract_response_candidate(endpoint_kind: str, body: dict) -> object:
    if endpoint_kind == "generate":
        return body.get("response")
    if endpoint_kind == "chat":
        message = body.get("message")
        if isinstance(message, dict):
            return message.get("content")
        return body.get("response")
    return None


def extract_error_detail(response: requests.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict):
            for key in ("error", "message", "detail"):
                value = payload.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
    except ValueError:
        pass

    text = response.text.strip()
    if not text:
        return "request failed"
    compact = re.sub(r"\s+", " ", text)
    return compact[:180]


def compact_attempt_warnings(attempt_warnings: list[str]) -> list[str]:
    if not attempt_warnings:
        return []
    unique = list(dict.fromkeys(attempt_warnings))
    if len(unique) <= 3:
        return unique
    return [*unique[:2], f"{len(unique) - 2} additional endpoint/model failures suppressed"]


def parse_json_object(candidate: object) -> dict | None:
    if isinstance(candidate, dict):
        return candidate
    if not isinstance(candidate, str):
        return None

    cleaned = strip_markdown_fences(candidate)
    candidates = [cleaned]
    extracted = extract_balanced_json_object(cleaned)
    if extracted and extracted not in candidates:
        candidates.append(extracted)

    for text in candidates:
        parsed = try_json_load(text)
        if isinstance(parsed, dict):
            return parsed

        repaired = text
        for _ in range(MAX_JSON_REPAIR_ATTEMPTS):
            repaired = repair_json_text(repaired)
            parsed = try_json_load(repaired)
            if isinstance(parsed, dict):
                return parsed

    return None


def try_json_load(raw: str) -> object | None:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def strip_markdown_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```json"):
        text = text[len("```json") :].strip()
    elif text.startswith("```"):
        text = text[len("```") :].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return "".join(ch for ch in text if ch == "\n" or ch == "\t" or ord(ch) >= 32)


def extract_balanced_json_object(raw: str) -> str | None:
    start = raw.find("{")
    if start == -1:
        return None

    in_string = False
    escaped = False
    depth = 0
    for index, char in enumerate(raw[start:], start=start):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_string:
            escaped = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return raw[start : index + 1]
    return raw[start:]


def repair_json_text(raw: str) -> str:
    repaired = raw.strip()
    repaired = re.sub(r",(\s*[}\]])", r"\1", repaired)
    repaired = re.sub(r",\s*$", "", repaired)

    stack: list[str] = []
    in_string = False
    escaped = False
    for char in repaired:
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_string:
            escaped = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char in "{[":
            stack.append(char)
        elif char == "}" and stack and stack[-1] == "{":
            stack.pop()
        elif char == "]" and stack and stack[-1] == "[":
            stack.pop()

    while stack:
        opener = stack.pop()
        repaired += "}" if opener == "{" else "]"

    repaired = re.sub(r",(\s*[}\]])", r"\1", repaired)
    return repaired
