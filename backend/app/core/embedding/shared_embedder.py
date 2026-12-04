"""Process-level shared SentenceTransformer singleton for bge-m3.

Both the architecture embedding pipeline and the CTI embedding pipeline
run inside the same Dramatiq worker process.  This module ensures they
share a **single** model instance instead of loading two copies.
"""

from __future__ import annotations

from threading import Lock

import structlog
import torch
from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.core.device import load_with_fallback, release_torch_memory, resolve_device

logger = structlog.get_logger(__name__)

_EMBEDDER: SentenceTransformer | None = None
_LOCK = Lock()


def get_shared_embedder() -> SentenceTransformer:
    """Return the process-wide bge-m3 SentenceTransformer, loading on first call."""
    global _EMBEDDER
    if _EMBEDDER is not None:
        return _EMBEDDER
    with _LOCK:
        if _EMBEDDER is not None:
            return _EMBEDDER

        model_name = settings.llm_embedding_model
        device_str = resolve_device("auto")

        def _load(dev: str) -> SentenceTransformer:
            dtype = torch.float16 if dev == "cuda" else torch.float32
            return SentenceTransformer(model_name, device=dev, model_kwargs={"dtype": dtype})

        _EMBEDDER = load_with_fallback(_load, device_str, model_name=model_name)
        logger.info(
            "shared_embedder_loaded",
            model=model_name,
            device=device_str,
        )
        return _EMBEDDER


def release_shared_embedder() -> None:
    """Unload the singleton and free CUDA cache."""
    global _EMBEDDER
    with _LOCK:
        _EMBEDDER = None
    release_torch_memory()
