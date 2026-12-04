"""Shared GPU/CPU device resolution and model loading with fallback."""

from __future__ import annotations

import gc
import os
import threading
from typing import Callable, TypeVar

import structlog

logger = structlog.get_logger(__name__)

T = TypeVar("T")

# Known CUDA error strings that indicate an unrecoverable GPU failure.
_CUDA_ERROR_MARKERS: tuple[str, ...] = (
    "CUDA error",
    "cudaErrorLaunchFailure",
    "cudaErrorMemoryAllocation",
    "CUDA out of memory",
    "AcceleratorError",
    "device-side assert",
)

# Global model loading progress status
_model_progress: dict[str, dict] = {}
_progress_lock = threading.Lock()


def update_model_progress(model_name: str, status: str, progress: float = 0.0, message: str = "") -> None:
    """Update the global model loading progress."""
    with _progress_lock:
        _model_progress[model_name] = {
            "status": status,
            "progress": progress,
            "message": message,
            "timestamp": __import__("time").time(),
        }


def get_model_progress() -> dict[str, dict]:
    """Get current model loading progress for all models."""
    with _progress_lock:
        return _model_progress.copy()


def is_cuda_error(exc: BaseException) -> bool:
    """Return True if *exc* looks like a CUDA/GPU runtime error."""
    msg = str(exc)
    return any(marker in msg for marker in _CUDA_ERROR_MARKERS)


def resolve_device(preferred: str = "auto") -> str:
    """Resolve the target device for model inference.

    Priority:
    1. ``FORCE_CPU=true`` env var → always ``"cpu"``
    2. ``preferred="cpu"`` → ``"cpu"``
    3. ``preferred="cuda"`` or ``"auto"`` → check ``torch.cuda.is_available()``
    4. Fallback → ``"cpu"``
    """
    if os.getenv("FORCE_CPU", "").lower() in ("1", "true", "yes"):
        return "cpu"
    if preferred == "cpu":
        return "cpu"
    if preferred in ("cuda", "auto"):
        try:
            import torch

            if torch.cuda.is_available():
                return "cuda"
        except ImportError:
            pass
    return "cpu"


def resolve_hf_device_int(preferred: str = "auto") -> int:
    """Like :func:`resolve_device` but returns the integer expected by
    HuggingFace ``pipeline(device=…)`` — ``0`` for CUDA, ``-1`` for CPU.
    """
    return 0 if resolve_device(preferred) == "cuda" else -1


def load_with_fallback(
    loader: Callable[[str], T],
    device: str,
    *,
    model_name: str,
) -> T:
    """Try loading on *device*; if CUDA fails, retry on CPU.

    *loader* must accept a single ``device`` string argument.
    """
    update_model_progress(model_name, "starting", 0.0, f"Starting download for {model_name}")
    
    if device == "cuda":
        try:
            update_model_progress(model_name, "downloading", 0.1, f"Downloading {model_name} for CUDA")
            result = loader(device)
            update_model_progress(model_name, "completed", 1.0, f"Successfully loaded {model_name} on CUDA")
            return result
        except Exception:
            logger.warning(
                "model_cuda_load_failed_falling_back_to_cpu",
                model=model_name,
            )
            update_model_progress(model_name, "retrying", 0.5, f"CUDA failed, retrying {model_name} on CPU")
            result = loader("cpu")
            update_model_progress(model_name, "completed", 1.0, f"Successfully loaded {model_name} on CPU")
            return result
    
    update_model_progress(model_name, "downloading", 0.1, f"Downloading {model_name} for CPU")
    result = loader(device)
    update_model_progress(model_name, "completed", 1.0, f"Successfully loaded {model_name} on CPU")
    return result


def load_hf_pipeline_with_fallback(
    task: str,
    model_name: str,
    *,
    preferred_device: str = "auto",
    **pipeline_kwargs,
):
    """Load a HuggingFace ``transformers.pipeline`` with GPU→CPU fallback.

    Returns the pipeline or ``None`` on total failure.
    """
    from transformers import pipeline as hf_pipeline

    device_int = resolve_hf_device_int(preferred_device)
    update_model_progress(model_name, "starting", 0.0, f"Starting HF pipeline download for {model_name}")
    
    try:
        update_model_progress(model_name, "downloading", 0.1, f"Downloading HF pipeline {model_name} for {'CUDA' if device_int == 0 else 'CPU'}")
        pipeline = hf_pipeline(task, model=model_name, device=device_int, **pipeline_kwargs)
        update_model_progress(model_name, "completed", 1.0, f"Successfully loaded HF pipeline {model_name}")
        return pipeline
    except Exception:
        if device_int == 0:
            logger.warning(
                "hf_pipeline_cuda_failed_falling_back_to_cpu",
                model=model_name,
                task=task,
            )
            update_model_progress(model_name, "retrying", 0.5, f"CUDA failed, retrying HF pipeline {model_name} on CPU")
            try:
                pipeline = hf_pipeline(task, model=model_name, device=-1, **pipeline_kwargs)
                update_model_progress(model_name, "completed", 1.0, f"Successfully loaded HF pipeline {model_name} on CPU")
                return pipeline
            except Exception:
                logger.exception("hf_pipeline_cpu_fallback_also_failed", model=model_name)
                update_model_progress(model_name, "failed", 0.0, f"Failed to load HF pipeline {model_name}")
                return None
        logger.exception("hf_pipeline_load_failed", model=model_name)
        update_model_progress(model_name, "failed", 0.0, f"Failed to load HF pipeline {model_name}")
        return None


def release_torch_memory() -> None:
    """Best-effort release of Python + CUDA cached memory."""
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            if hasattr(torch.cuda, "ipc_collect"):
                torch.cuda.ipc_collect()
    except Exception:  # noqa: BLE001
        return None
