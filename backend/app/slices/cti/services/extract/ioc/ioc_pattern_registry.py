"""Compiled regex patterns and per-type confidence map for IOC extraction."""

from __future__ import annotations

import re

from app.slices.cti.enums import IocType


class IocPatternRegistry:
    """Holds compiled regex patterns and default confidence scores for each IOC type."""

    def __init__(self) -> None:
        self.patterns: dict[IocType, re.Pattern[str]] = {
            IocType.IPV4: re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
            IocType.IPV6: re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b"),
            IocType.DOMAIN: re.compile(
                r"(?<!@)\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
                r"(?:[a-zA-Z]{2,63}|xn--[a-zA-Z0-9-]{2,59})\b"
            ),
            IocType.URL: re.compile(r"https?://[^\s<>'\"]+"),
            IocType.MD5: re.compile(r"\b[a-fA-F0-9]{32}\b"),
            IocType.SHA1: re.compile(r"\b[a-fA-F0-9]{40}\b"),
            IocType.SHA256: re.compile(r"\b[a-fA-F0-9]{64}\b"),
            IocType.CVE: re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE),
            IocType.EMAIL: re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[A-Za-z]{2,}"),
            IocType.FILENAME: re.compile(
                r"\b[\w.-]+\.(?:exe|dll|ps1|bat|sh|py|js|docm?|xlsm?|pdf|zip|rar|7z)\b",
                re.IGNORECASE,
            ),
        }

        self.default_confidence: dict[IocType, float] = {
            IocType.SHA256: 0.95,
            IocType.SHA1: 0.93,
            IocType.MD5: 0.90,
            IocType.CVE: 0.95,
            IocType.URL: 0.88,
            IocType.IPV4: 0.80,
            IocType.IPV6: 0.85,
            IocType.EMAIL: 0.80,
            IocType.DOMAIN: 0.75,
            IocType.FILENAME: 0.72,
        }

    def get_pattern(self, ioc_type: IocType) -> re.Pattern[str] | None:
        return self.patterns.get(ioc_type)

    def get_confidence(self, ioc_type: IocType) -> float | None:
        return self.default_confidence.get(ioc_type)
