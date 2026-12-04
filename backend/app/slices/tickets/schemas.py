"""Pydantic schemas for tickets slice."""

from pydantic import BaseModel

class SliceSchema(BaseModel):
    id: str
