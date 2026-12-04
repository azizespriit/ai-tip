"""Text normalization utilities for Stage-2 cleaned editorial bodies."""

from __future__ import annotations

import re
import unicodedata


class TextNormalizationService:
    def normalize(self, text: str) -> str:
        repaired = self._repair_text(text)
        normalized = unicodedata.normalize("NFKC", repaired)
        normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")

        lines = normalized.split("\n")
        cleaned_lines: list[str] = []
        pending_blank = False

        for line in lines:
            compressed = re.sub(r"[ \t\f\v]+", " ", line).strip()
            if not compressed:
                pending_blank = True
                continue
            if pending_blank and cleaned_lines:
                cleaned_lines.append("")
            cleaned_lines.append(compressed)
            pending_blank = False

        return "\n".join(cleaned_lines).strip()

    def _repair_text(self, text: str) -> str:
        try:
            import ftfy  # type: ignore[import-not-found]
        except Exception:  # noqa: BLE001
            return text

        try:
            return ftfy.fix_text(text)
        except Exception:  # noqa: BLE001
            return text
