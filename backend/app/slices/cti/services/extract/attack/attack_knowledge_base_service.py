"""ATT&CK Knowledge Base — loads and indexes the technique corpus JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)


@dataclass(slots=True, frozen=True)
class AttackTechniqueEntry:
    """Single ATT&CK technique from the bundled corpus."""

    technique_id: str
    technique_name: str
    tactic: str
    description: str


class AttackKnowledgeBaseService:
    """Loads ``attack_techniques.json`` and provides O(1) lookups.

    Indices are built once on construction:
    * ``by_id``   – ``dict[str, AttackTechniqueEntry]``
    * ``by_name`` – ``dict[str, AttackTechniqueEntry]`` (lower-cased key)
    * ``by_tactic`` – ``dict[str, list[AttackTechniqueEntry]]``
    """

    def __init__(self, corpus_path: str | Path) -> None:
        self.corpus_path = Path(corpus_path)
        self.attack_version: str = ""
        self.techniques: list[AttackTechniqueEntry] = []
        self.by_id: dict[str, AttackTechniqueEntry] = {}
        self.by_name: dict[str, AttackTechniqueEntry] = {}
        self.by_tactic: dict[str, list[AttackTechniqueEntry]] = {}
        self._load()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get_by_id(self, technique_id: str) -> AttackTechniqueEntry | None:
        return self.by_id.get(technique_id.upper())

    def get_by_name(self, name: str) -> AttackTechniqueEntry | None:
        return self.by_name.get(name.strip().lower())

    def get_by_tactic(self, tactic: str) -> list[AttackTechniqueEntry]:
        return self.by_tactic.get(tactic.strip().lower(), [])

    def descriptions(self) -> list[str]:
        """Return technique descriptions in stable order (same as ``self.techniques``)."""
        return [t.description for t in self.techniques]

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _load(self) -> None:
        if not self.corpus_path.exists():
            logger.error("attack_corpus_not_found", path=str(self.corpus_path))
            return

        with open(self.corpus_path, encoding="utf-8") as fh:
            data = json.load(fh)

        self.attack_version = data.get("attack_version", "unknown")

        for raw in data.get("techniques", []):
            entry = AttackTechniqueEntry(
                technique_id=raw["technique_id"],
                technique_name=raw["technique_name"],
                tactic=raw.get("tactic", ""),
                description=raw.get("description", ""),
            )
            self.techniques.append(entry)
            self.by_id[entry.technique_id.upper()] = entry
            self.by_name[entry.technique_name.lower()] = entry
            self.by_tactic.setdefault(entry.tactic.lower(), []).append(entry)

        logger.info(
            "attack_knowledge_base_loaded",
            version=self.attack_version,
            technique_count=len(self.techniques),
        )
