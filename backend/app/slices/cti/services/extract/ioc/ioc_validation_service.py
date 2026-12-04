"""IOC structural validation."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

from app.slices.cti.enums import IocType


class IocValidationService:
    """Validates that a normalised IOC value is structurally correct."""

    _DOMAIN_RE = re.compile(
        r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$"
    )
    _HEX_MD5_RE = re.compile(r"^[a-f0-9]{32}$")
    _HEX_SHA1_RE = re.compile(r"^[a-f0-9]{40}$")
    _HEX_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
    _CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,7}$")
    _EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}$")
    _FILENAME_RE = re.compile(
        r"^[\w.-]+\.(?:exe|dll|ps1|bat|sh|py|js|docm?|xlsm?|pdf|zip|rar|7z)$",
        re.IGNORECASE,
    )
    _KNOWN_GENERIC_TLDS = frozenset({
        "academy", "ai", "app", "asia", "biz", "blog", "cloud", "club", "com",
        "company", "dev", "digital", "edu", "email", "example", "finance", "fun",
        "gov", "help", "info", "int", "io", "it", "live", "ltd", "media", "mil",
        "mobi", "name", "net", "news", "online", "org", "page", "pro", "pub",
        "ren", "run", "security", "shop", "site", "store", "tech", "today", "top",
        "tv", "uk", "us", "wiki", "work", "world", "xyz", "zone",
    })

    def is_valid(self, *, ioc_type: IocType, value: str) -> bool:
        if not value:
            return False
        if ioc_type == IocType.IPV4:
            return self._valid_ipv4(value)
        if ioc_type == IocType.IPV6:
            return self._valid_ipv6(value)
        if ioc_type == IocType.DOMAIN:
            return self._valid_domain(value)
        if ioc_type == IocType.URL:
            return self._valid_url(value)
        if ioc_type == IocType.MD5:
            return bool(self._HEX_MD5_RE.match(value))
        if ioc_type == IocType.SHA1:
            return bool(self._HEX_SHA1_RE.match(value))
        if ioc_type == IocType.SHA256:
            return bool(self._HEX_SHA256_RE.match(value))
        if ioc_type == IocType.CVE:
            return bool(self._CVE_RE.match(value))
        if ioc_type == IocType.EMAIL:
            return self._valid_email(value)
        if ioc_type == IocType.FILENAME:
            return bool(self._FILENAME_RE.match(value))
        return False

    # -- private validators --

    def _valid_ipv4(self, value: str) -> bool:
        try:
            ipaddress.IPv4Address(value)
            return True
        except Exception:  # noqa: BLE001
            return False

    def _valid_ipv6(self, value: str) -> bool:
        try:
            ipaddress.IPv6Address(value)
            return True
        except Exception:  # noqa: BLE001
            return False

    def _valid_url(self, value: str) -> bool:
        try:
            parsed = urlsplit(value)
        except Exception:  # noqa: BLE001
            return False
        if parsed.scheme not in {"http", "https"}:
            return False
        host = parsed.hostname
        if not host:
            return False
        if self._valid_ipv4(host) or self._valid_ipv6(host):
            return True
        return self._valid_domain(host)

    def _valid_domain(self, value: str) -> bool:
        domain = (value or "").strip().lower().rstrip(".")
        if not domain or not self._DOMAIN_RE.match(domain):
            return False
        return self._has_valid_tld(domain)

    def _valid_email(self, value: str) -> bool:
        lowered = (value or "").strip().lower()
        if not self._EMAIL_RE.match(lowered):
            return False
        _, _, domain = lowered.rpartition("@")
        return self._valid_domain(domain)

    def _has_valid_tld(self, domain: str) -> bool:
        tld = domain.rsplit(".", 1)[-1]
        if tld.startswith("xn--"):
            return 4 <= len(tld) <= 63
        if len(tld) == 2 and tld.isalpha():
            return True
        return tld in self._KNOWN_GENERIC_TLDS
