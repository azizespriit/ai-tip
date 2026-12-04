"""Shared pagination schema contracts."""

from pydantic import BaseModel


class PageParams(BaseModel):
    page: int = 1
    per_page: int = 20


class PageMeta(BaseModel):
    total: int
    page: int
    per_page: int
    pages: int
