"""Pydantic schemas for chatbot slice."""

from pydantic import BaseModel

class SliceSchema(BaseModel):
    id: str
