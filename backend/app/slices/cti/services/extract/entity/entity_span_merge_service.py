"""BIO span merging for overlapping NER chunks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class MergedSpan:
    """A single entity span with global offsets and best score."""

    entity_group: str
    value: str
    score: float
    start: int
    end: int


class EntitySpanMergeService:
    """Merges NER results from overlapping chunks into deduplicated global spans.

    When the same entity appears in the overlap region of two chunks, the
    instance with the higher score is kept.
    """

    def merge(
        self,
        chunk_results: list[tuple[int, list]],
    ) -> list[MergedSpan]:
        """Merge chunk-level NER results.

        Parameters
        ----------
        chunk_results:
            List of ``(chunk_offset, entities)`` where each entity has
            ``entity_group``, ``word``, ``score``, ``start``, ``end`` (all
            relative to the chunk text — ``start``/``end`` are character
            positions within the chunk).
        """
        raw_spans: list[MergedSpan] = []
        for chunk_offset, entities in chunk_results:
            for ent in entities:
                raw_spans.append(
                    MergedSpan(
                        entity_group=ent.entity_group,
                        value=ent.word.strip(),
                        score=ent.score,
                        start=chunk_offset + ent.start,
                        end=chunk_offset + ent.end,
                    )
                )

        if not raw_spans:
            return []

        raw_spans.sort(key=lambda s: (s.start, -s.score))

        merged: list[MergedSpan] = []
        for span in raw_spans:
            if merged and self._overlaps(merged[-1], span):
                if span.score > merged[-1].score:
                    merged[-1] = span
            else:
                merged.append(span)
        return merged

    @staticmethod
    def _overlaps(a: MergedSpan, b: MergedSpan) -> bool:
        return (
            a.entity_group == b.entity_group
            and a.value.lower() == b.value.lower()
            and b.start < a.end
        )
