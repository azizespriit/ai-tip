"""SecureBERT NER client — thread-safe singleton HuggingFace pipeline."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from threading import Lock

import structlog

from app.core.config import settings
from app.core.device import release_torch_memory, resolve_device

logger = structlog.get_logger(__name__)


@dataclass(slots=True, frozen=True)
class SecureBertEntity:
    """Raw NER span returned by the model."""

    entity_group: str
    word: str
    score: float
    start: int
    end: int


class SecureBertClient:
    """Thread-safe singleton for cisco-ai/SecureBERT2.0-NER token-classification.

    Model loading is lazy: the first call to ``extract()`` triggers download
    and initialization.  Subsequent calls reuse the cached pipeline.
    """

    _pipeline = None
    _lock = Lock()

    def __init__(
        self,
        *,
        model_name: str = "cisco-ai/SecureBERT2.0-NER",
        device: str = "auto",
        timeout_seconds: int = 120,
        batch_size: int = 8,
        enabled: bool = True,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.timeout_seconds = timeout_seconds
        self.batch_size = batch_size
        self.enabled = enabled

    _force_cpu: bool = False

    def extract(self, text: str) -> list[SecureBertEntity]:
        if not self.enabled:
            logger.debug("securebert_extract_disabled")
            return []
        if not text or not text.strip():
            return []
        results = self.batch_extract([text])
        return results[0]

    def batch_extract(self, texts: list[str]) -> list[list[SecureBertEntity]]:
        """Process multiple texts in a single batched pipeline call.

        Returns a list of entity lists, one per input text.
        """
        if not self.enabled:
            logger.debug("securebert_extract_disabled")
            return [[] for _ in texts]

        # Track which indices have valid (non-empty) text
        valid_indices: list[int] = []
        valid_texts: list[str] = []
        for i, t in enumerate(texts):
            if t and t.strip():
                valid_indices.append(i)
                valid_texts.append(t)

        if not valid_texts:
            return [[] for _ in texts]

        pipeline = self._get_pipeline()
        if pipeline is None:
            return [[] for _ in texts]

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(pipeline, valid_texts, batch_size=self.batch_size)
                raw_batch = future.result(timeout=self.timeout_seconds)
        except FuturesTimeoutError:
            logger.warning("securebert_extract_timeout", timeout=self.timeout_seconds, chunk_count=len(valid_texts))
            return [[] for _ in texts]
        except Exception as exc:  # noqa: BLE001
            from app.core.device import is_cuda_error

            if is_cuda_error(exc):
                self._reset_to_cpu()
            logger.exception("securebert_extract_error")
            return [[] for _ in texts]
        finally:
            if settings.release_after_inference:
                self._release_after_inference()

        # When a single text is passed, pipeline returns a flat list instead
        # of a list-of-lists. Normalise to list-of-lists.
        if valid_texts and len(valid_texts) == 1:
            raw_batch = [raw_batch]

        results: list[list[SecureBertEntity]] = [[] for _ in texts]
        for idx, raw_results in zip(valid_indices, raw_batch):
            entities: list[SecureBertEntity] = []
            for item in raw_results or []:
                entities.append(
                    SecureBertEntity(
                        entity_group=item.get("entity_group", item.get("entity", "")),
                        word=item.get("word", ""),
                        score=float(item.get("score", 0.0)),
                        start=int(item.get("start", 0)),
                        end=int(item.get("end", 0)),
                    )
                )
            results[idx] = entities
        return results

    def warmup(self) -> None:
        """Pre-load the model (called from background warmup thread)."""
        self._get_pipeline()

    def _reset_to_cpu(self) -> None:
        """Discard the CUDA pipeline so the next call reloads on CPU."""
        with SecureBertClient._lock:
            SecureBertClient._pipeline = None
            SecureBertClient._force_cpu = True
            logger.warning("securebert_cuda_inference_failed_resetting_to_cpu")

    def _release_after_inference(self) -> None:
        """Unload singleton pipeline and free CUDA cache to minimize VRAM residency."""
        with SecureBertClient._lock:
            SecureBertClient._pipeline = None
        release_torch_memory()

    def _get_pipeline(self):
        if SecureBertClient._pipeline is not None:
            return SecureBertClient._pipeline
        with SecureBertClient._lock:
            if SecureBertClient._pipeline is not None:
                return SecureBertClient._pipeline
            from app.core.device import load_hf_pipeline_with_fallback

            preferred = "cpu" if SecureBertClient._force_cpu else resolve_device(settings.cti_stage3_device)

            # Load a fast tokenizer explicitly to suppress
            # "Tokenizer does not support real words" warning.
            from transformers import AutoTokenizer
            tokenizer = AutoTokenizer.from_pretrained(self.model_name, use_fast=True)

            SecureBertClient._pipeline = load_hf_pipeline_with_fallback(
                "token-classification",
                self.model_name,
                preferred_device=preferred,
                aggregation_strategy="first",
                tokenizer=tokenizer,
            )
            if SecureBertClient._pipeline is not None:
                logger.info("securebert_model_loaded", model=self.model_name, forced_cpu=SecureBertClient._force_cpu)
        return SecureBertClient._pipeline
