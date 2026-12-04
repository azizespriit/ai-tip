"""Prompt loading/rendering utilities."""

from __future__ import annotations

from pathlib import Path

from app.slices.architecture.services.extraction_constants import PROMPT_FILES


_PROMPT_CACHE: dict[str, str] = {}


def load_prompt_template(filename: str) -> str:
    cached = _PROMPT_CACHE.get(filename)
    if cached is not None:
        return cached

    path = Path(__file__).resolve().parents[1] / "prompts" / filename
    template = path.read_text(encoding="utf-8")
    _PROMPT_CACHE[filename] = template
    return template


def render_prompt(prompt_key: str, variables: dict[str, str]) -> str:
    filename = PROMPT_FILES[prompt_key]
    template = load_prompt_template(filename)
    rendered = template
    for key, value in variables.items():
        rendered = rendered.replace(f"{{{key}}}", value)
    return rendered

