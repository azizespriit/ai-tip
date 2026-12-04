"""CTI client exports with lazy imports.

This keeps lightweight processes (for example scheduler) from importing
ML-heavy modules unless they are actually needed.
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.slices.cti.clients.attack_bert_client import AttackBertClient
    from app.slices.cti.clients.classifier_client import ClassifierClient
    from app.slices.cti.clients.embedding_client import EmbeddingClient
    from app.slices.cti.clients.epss_client import EpssClient
    from app.slices.cti.clients.http_article_client import HttpArticleClient
    from app.slices.cti.clients.kev_client import KevClient
    from app.slices.cti.clients.nvd_client import NvdClient
    from app.slices.cti.clients.qdrant_client import CtiQdrantClient
    from app.slices.cti.clients.rss_client import RssClient
    from app.slices.cti.clients.securebert_client import SecureBertClient

__all__ = [
    "AttackBertClient",
    "ClassifierClient",
    "CtiQdrantClient",
    "EmbeddingClient",
    "EpssClient",
    "HttpArticleClient",
    "KevClient",
    "NvdClient",
    "RssClient",
    "SecureBertClient",
]

_CLIENT_MODULES = {
    "AttackBertClient": "app.slices.cti.clients.attack_bert_client",
    "ClassifierClient": "app.slices.cti.clients.classifier_client",
    "CtiQdrantClient": "app.slices.cti.clients.qdrant_client",
    "EmbeddingClient": "app.slices.cti.clients.embedding_client",
    "EpssClient": "app.slices.cti.clients.epss_client",
    "HttpArticleClient": "app.slices.cti.clients.http_article_client",
    "KevClient": "app.slices.cti.clients.kev_client",
    "NvdClient": "app.slices.cti.clients.nvd_client",
    "RssClient": "app.slices.cti.clients.rss_client",
    "SecureBertClient": "app.slices.cti.clients.securebert_client",
}


def __getattr__(name: str):
    module_name = _CLIENT_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(module_name)
    return getattr(module, name)
