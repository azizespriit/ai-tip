"""Stage-4 CVE candidate discovery and normalization."""

from __future__ import annotations

import re


_CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,7}$")


class CveDiscoveryService:
    def discover(self, *, cve_candidates: list[str], iocs: list[dict]) -> list[str]:
        discovered: list[str] = []
        seen: set[str] = set()

        def _add(raw_value: str | None) -> None:
            normalized = self.normalize(raw_value)
            if normalized is None or normalized in seen:
                return
            seen.add(normalized)
            discovered.append(normalized)

        for candidate in cve_candidates or []:
            _add(candidate)

        for ioc in iocs or []:
            if (ioc or {}).get("ioc_type") != "cve":
                continue
            _add((ioc or {}).get("value"))

        return discovered

    def normalize(self, value: str | None) -> str | None:
        if not value:
            return None
        normalized = value.strip().upper()
        if not normalized.startswith("CVE-"):
            return None
        if not _CVE_PATTERN.match(normalized):
            return None
        return normalized
