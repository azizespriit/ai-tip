"""Infrastructure services for chatbot slice."""

from app.slices.chatbot.infrastructure.ollama_client import (
    OllamaClient,
    close_ollama_client,
    get_ollama_client,
)

__all__ = ["OllamaClient", "get_ollama_client", "close_ollama_client"]
