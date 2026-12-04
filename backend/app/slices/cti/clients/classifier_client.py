"""mDeBERTa zero-shot classification client — thread-safe singleton HuggingFace pipeline."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from threading import Lock

import structlog

from app.core.config import settings
from app.core.device import release_torch_memory, resolve_device

logger = structlog.get_logger(__name__)


@dataclass(slots=True, frozen=True)
class ClassificationResult:
    """A single label+score returned by the zero-shot classifier."""

    label: str
    score: float


class ClassifierClient:
    """Thread-safe singleton for mDeBERTa zero-shot classification.

    Lazy-loads the HuggingFace pipeline on first ``classify()`` call.
    """

    _pipeline = None
    _lock = Lock()
    _force_cpu: bool = False

    def __init__(
        self,
        *,
        model_name: str = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7",
        device: str = "auto",
        timeout_seconds: int = 60,
        enabled: bool = True,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.timeout_seconds = timeout_seconds
        self.enabled = enabled

    def classify(
        self,
        text: str,
        *,
        candidate_labels: list[str],
        hypothesis_template: str = "This cybersecurity article is about {}.",
        multi_label: bool = True,
    ) -> list[ClassificationResult]:
        if not self.enabled:
            logger.debug("classifier_disabled")
            return []
        if not text or not text.strip() or not candidate_labels:
            return []
        pipeline = self._get_pipeline()
        if pipeline is None:
            return []
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    pipeline,
                    text,
                    candidate_labels=candidate_labels,
                    hypothesis_template=hypothesis_template,
                    multi_label=multi_label,
                )
                raw = future.result(timeout=self.timeout_seconds)
        except FuturesTimeoutError:
            logger.warning("classifier_timeout", timeout=self.timeout_seconds)
            return []
        except Exception as exc:  # noqa: BLE001
            from app.core.device import is_cuda_error

            if is_cuda_error(exc):
                self._reset_to_cpu()
            logger.exception("classifier_error")
            return []
        finally:
            if settings.release_after_inference:
                self._release_after_inference()

        labels = raw.get("labels", [])
        scores = raw.get("scores", [])
        return [
            ClassificationResult(label=label, score=float(score))
            for label, score in zip(labels, scores)
        ]

    def warmup(self) -> None:
        self._get_pipeline()

    def _reset_to_cpu(self) -> None:
        """Discard the CUDA pipeline so the next call reloads on CPU."""
        with ClassifierClient._lock:
            ClassifierClient._pipeline = None
            ClassifierClient._force_cpu = True
            logger.warning("classifier_cuda_inference_failed_resetting_to_cpu")

    def _release_after_inference(self) -> None:
        """Unload singleton pipeline and free CUDA cache to minimize VRAM residency."""
        with ClassifierClient._lock:
            ClassifierClient._pipeline = None
        release_torch_memory()

    def _get_pipeline(self):
        if ClassifierClient._pipeline is not None:
            return ClassifierClient._pipeline
        with ClassifierClient._lock:
            if ClassifierClient._pipeline is not None:
                return ClassifierClient._pipeline
            from app.core.device import load_hf_pipeline_with_fallback

            preferred = "cpu" if ClassifierClient._force_cpu else resolve_device(settings.cti_stage3_device)
            ClassifierClient._pipeline = load_hf_pipeline_with_fallback(
                "zero-shot-classification",
                self.model_name,
                preferred_device=preferred,
            )
            if ClassifierClient._pipeline is not None:
                logger.info("classifier_model_loaded", model=self.model_name, forced_cpu=ClassifierClient._force_cpu)
        return ClassifierClient._pipeline
