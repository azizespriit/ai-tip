"""Shared type aliases."""

from typing import Annotated
from uuid import UUID

from pydantic import Field

UUIDStr = Annotated[str, Field(min_length=1)]
EntityId = UUID
