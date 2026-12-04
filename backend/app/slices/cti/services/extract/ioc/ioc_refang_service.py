"""IOC refanging service — converts defanged text back to standard form."""

from __future__ import annotations

import re


class IocRefangService:
    """Converts common defanging patterns back to their original IOC values."""

    def refang(self, text: str) -> str:
        if not text:
            return ""
        result = text
        result = re.sub(r"\bhxxps://", "https://", result, flags=re.IGNORECASE)
        result = re.sub(r"\bhxxp://", "http://", result, flags=re.IGNORECASE)
        result = result.replace("[://]", "://")
        result = result.replace("[.]", ".")
        result = result.replace("[@]", "@")
        result = result.replace("[:]", ":")
        return result
