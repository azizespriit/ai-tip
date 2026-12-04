"""Pre-download all Hugging Face models used by the CTI pipeline.

Run once after ``pip install -r requirements.txt`` to avoid first-request
delays and network errors during production processing.

Usage::

    python -m app.cli.warmup          # download all
    python -m app.cli.warmup --list   # list models without downloading
"""

from __future__ import annotations

import argparse
import sys
import time

_MODELS: list[tuple[str, str]] = [
    ("BAAI/bge-m3", "sentence-transformers"),
    ("BAAI/bge-reranker-v2-m3", "sentence-transformers"),
    ("cisco-ai/SecureBERT2.0-NER", "transformers"),
    ("MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7", "transformers"),
    ("jackaduma/SecBERT", "sentence-transformers"),
]


def _download_sentence_transformer(name: str) -> None:
    from sentence_transformers import SentenceTransformer

    SentenceTransformer(name, device="cpu")


def _download_transformers(name: str) -> None:
    from transformers import AutoTokenizer, AutoModel

    AutoTokenizer.from_pretrained(name)
    AutoModel.from_pretrained(name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-download ML models")
    parser.add_argument("--list", action="store_true", help="List models and exit")
    args = parser.parse_args()

    if args.list:
        for name, lib in _MODELS:
            print(f"  {name}  ({lib})")
        sys.exit(0)

    for name, lib in _MODELS:
        print(f"Downloading {name} ...", end=" ", flush=True)
        t0 = time.monotonic()
        try:
            if lib == "sentence-transformers":
                _download_sentence_transformer(name)
            else:
                _download_transformers(name)
            elapsed = time.monotonic() - t0
            print(f"OK ({elapsed:.1f}s)")
        except Exception as exc:  # noqa: BLE001
            print(f"FAILED: {exc}")

    print("\nWarmup complete.")


if __name__ == "__main__":
    main()
