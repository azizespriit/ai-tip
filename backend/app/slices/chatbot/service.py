"""Public service entrypoint for chatbot slice."""

from app.slices.chatbot.application import ChatbotService

__all__ = ["ChatbotService"]
