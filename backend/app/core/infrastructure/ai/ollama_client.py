"""Shared Ollama client wiring."""

import requests

from app.core.config import settings


def ollama_tags() -> requests.Response:
    return requests.get(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=5)
