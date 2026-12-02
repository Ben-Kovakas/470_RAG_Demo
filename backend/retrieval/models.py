"""Shared inputs and ranked results for both retrieval methods."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass


# Python's dataclasses library creates the immutable document and search-hit records.
@dataclass(frozen=True, slots=True)
class Document:
    item_id: str
    text: str
    name: str = ""


@dataclass(frozen=True, slots=True)
class SearchHit:
    item_id: str
    score: float
    rank: int


def validate_documents(documents: Iterable[Document]) -> tuple[Document, ...]:
    # Document validation logic
    corpus = tuple(documents)
    seen = set()
    for document in corpus:
        if not document.item_id.strip() or not document.text.strip():
            raise ValueError("Documents must have a nonblank ID and text.")
        if document.item_id in seen:
            raise ValueError(f"Duplicate document ID: {document.item_id!r}")
        seen.add(document.item_id)
    return corpus


def rank_scores(
    documents: Sequence[Document], scores: Iterable[float]
) -> list[SearchHit]:
    # Score ranking logic
    # Python's stable sort preserves input order when scores tie.
    pairs = sorted(
        zip(documents, scores, strict=True), key=lambda pair: pair[1], reverse=True
    )
    return [
        SearchHit(document.item_id, score, rank)
        for rank, (document, score) in enumerate(pairs, start=1)
    ]
