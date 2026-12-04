"""Per-type IOC value normalisation."""

from __future__ import annotations

import re
from urllib.parse import urlsplit, urlunsplit

from app.slices.cti.enums import IocType


class IocNormalizationService:
    """Normalises raw IOC values into canonical form."""

    _CVE_RE = re.compile(r"^cve-(\d{4})-(\d{4,7})$", re.IGNORECASE)

    def normalize(self, *, ioc_type: IocType, value: str) -> str:
        raw = (value or "").strip().strip(" \t\r\n\"'<>")
        if not raw:
            return ""

        if ioc_type in {IocType.MD5, IocType.SHA1, IocType.SHA256}:
            return raw.lower()
        if ioc_type == IocType.CVE:
            match = self._CVE_RE.match(raw)
            if not match:
                return raw.upper()
            year, number = match.groups()
            return f"CVE-{year}-{number}"
        if ioc_type == IocType.DOMAIN:
            return raw.lower().rstrip(".")
        if ioc_type == IocType.EMAIL:
            local, _, domain = raw.partition("@")
            return f"{local}@{domain.lower()}" if domain else raw.lower()
        if ioc_type == IocType.FILENAME:
            return raw.lower()
        if ioc_type == IocType.URL:
            raw = raw.rstrip(".,;)")
            return self._normalize_url(raw)
        if ioc_type == IocType.IPV6:
            return raw.lower()
        return raw

    def _normalize_url(self, raw_url: str) -> str:
        try:
            parsed = urlsplit(raw_url)
        except Exception:  # noqa: BLE001
            return raw_url.strip()
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        path = parsed.path or "/"
        normalized = urlunsplit((scheme, netloc, path, parsed.query, ""))
        return normalized.rstrip("/") if path != "/" else normalized
