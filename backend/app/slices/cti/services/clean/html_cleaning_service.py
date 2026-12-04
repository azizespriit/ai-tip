"""HTML cleanup helpers for Stage-2 fallback extraction."""

from __future__ import annotations

from bs4 import BeautifulSoup


class HtmlCleaningService:
    def strip_boilerplate(self, html: str) -> str:
        soup = BeautifulSoup(html or "", "lxml")
        for tag in ("script", "style", "noscript", "header", "footer", "nav", "aside", "form"):
            for node in soup.find_all(tag):
                node.decompose()
        return str(soup)
