"""Canonical content-hash computation for Stage-2 cleaned text."""

from __future__ import annotations

import hashlib
import re


class ContentHashService:
    def compute(self, cleaned_text: str) -> str:
        canonical = self._canonicalize(cleaned_text)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _canonicalize(self, text: str) -> str:
        normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
        normalized = "\n".join(line.strip() for line in normalized.split("\n"))
        normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
        return normalized
