"""ATTACK-BERT embedding client — thread-safe singleton SentenceTransformer."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from threading import Lock

import numpy as np
import structlog

from app.core.config import settings
from app.core.device import release_torch_memory

logger = structlog.get_logger(__name__)


class AttackBertClient:
    """Thread-safe singleton for ``jackaduma/SecBERT`` sentence embeddings.

    Used by the SMET retrieval pipeline to embed article sentences and
    ATT&CK technique descriptions.  Model loading is lazy: the first call
    triggers download and initialisation.
    """

    _model = None
    _lock = Lock()

    def __init__(
        self,
        *,
        model_name: str = "jackaduma/SecBERT",
        device: str = "auto",
        timeout_seconds: int = 120,
        batch_size: int = 32,
        enabled: bool = True,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.timeout_seconds = timeout_seconds
        self.batch_size = batch_size
        self.enabled = enabled

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Return (N, dim) float32 embeddings for *texts*.

        Returns an empty ``(0, 0)`` array on failure or when disabled.
        """
        if not self.enabled or not texts:
            return np.empty((0, 0), dtype=np.float32)

        model = self._get_model()
        if model is None:
            return np.empty((0, 0), dtype=np.float32)

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    model.encode,
                    texts,
                    batch_size=self.batch_size,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                )
                embeddings: np.ndarray = future.result(timeout=self.timeout_seconds)
            return embeddings.astype(np.float32)
        except FuturesTimeoutError:
            logger.warning("attack_bert_embed_timeout", count=len(texts), timeout=self.timeout_seconds)
            return np.empty((0, 0), dtype=np.float32)
        except Exception:  # noqa: BLE001
            logger.exception("attack_bert_embed_error", count=len(texts))
            return np.empty((0, 0), dtype=np.float32)
        finally:
            if settings.release_after_inference:
                self._release_after_inference()

    def embed_text(self, text: str) -> np.ndarray:
        """Embed a single string.  Returns shape ``(dim,)``."""
        result = self.embed_texts([text])
        if result.size == 0:
            return np.empty((0,), dtype=np.float32)
        return result[0]

    def warmup(self) -> None:
        """Pre-load the model (called from background warmup thread)."""
        self._get_model()

    def _release_after_inference(self) -> None:
        """Unload singleton model and free CUDA cache to minimize VRAM residency."""
        with AttackBertClient._lock:
            AttackBertClient._model = None
        release_torch_memory()

    # ------------------------------------------------------------------
    # Lazy singleton loader
    # ------------------------------------------------------------------

    def _get_model(self):
        if AttackBertClient._model is not None:
            return AttackBertClient._model

        with AttackBertClient._lock:
            if AttackBertClient._model is not None:
                return AttackBertClient._model
            try:
                from sentence_transformers import SentenceTransformer

                from app.core.device import load_with_fallback, resolve_device

                device_str = resolve_device(settings.cti_stage3_device)

                def _load(dev: str) -> SentenceTransformer:
                    return SentenceTransformer(self.model_name, device=dev)

                AttackBertClient._model = load_with_fallback(
                    _load, device=device_str, model_name=self.model_name,
                )
                logger.info("attack_bert_model_loaded", model=self.model_name)
            except Exception:  # noqa: BLE001
                logger.exception("attack_bert_model_load_failed", model=self.model_name)
                return None
        return AttackBertClient._model
