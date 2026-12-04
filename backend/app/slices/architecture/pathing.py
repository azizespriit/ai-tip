"""Path resolution helpers for architecture document storage."""

from __future__ import annotations

from pathlib import Path


_BACKEND_ROOT = Path(__file__).resolve().parents[3]
_REPO_ROOT = _BACKEND_ROOT.parent


def _coerce_path(path_value: str | Path) -> Path:
    text = str(path_value).strip()
    # Normalize Windows separators so Linux workers can resolve legacy DB values.
    # Use os.fspath-safe replacement: replace literal backslashes (both escaped and raw).
    normalized = text.replace("\\\\", "/").replace("\\", "/")

    lowered = normalized.lower()
    uploads_index = lowered.find("uploads/")
    if uploads_index != -1:
        normalized = normalized[uploads_index:]

    return Path(normalized)


def resolve_architecture_path(path_value: str | Path) -> Path:
    """Resolve document paths consistently across API and worker processes.

    New uploads should be stored as absolute paths, but legacy rows may keep
    relative values (e.g., uploads/architecture/<user>/<file>.pdf). This helper
    resolves both safely regardless of current working directory.
    """
    raw = _coerce_path(path_value)
    if raw.is_absolute() and raw.exists():
        return raw

    # Legacy rows may contain absolute host-specific paths (e.g., C:\\...\\backend\\uploads\\...).
    # If such path is not valid in the current runtime, rebuild from the uploads segment.
    if raw.is_absolute():
        lowered_parts = [part.lower() for part in raw.parts]
        if "uploads" in lowered_parts:
            uploads_index = lowered_parts.index("uploads")
            raw = Path(*raw.parts[uploads_index:])

    candidates = [
        (_BACKEND_ROOT / raw).resolve(),
        (_REPO_ROOT / raw).resolve(),
        (Path.cwd() / raw).resolve(),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    # Default deterministic location for unresolved relative paths.
    return (_BACKEND_ROOT / raw).resolve()
