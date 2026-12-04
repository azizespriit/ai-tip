"""Public router entrypoint for CTI slice."""

from app.slices.cti.api import router

__all__ = ["router"]
