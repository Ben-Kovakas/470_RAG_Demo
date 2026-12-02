"""Reciprocal rank fusion for ranked lists with one-based ranks."""

from .models import SearchHit

RRF_K = 60


def fuse_rankings(*rankings: list[SearchHit], k: int = RRF_K) -> list[SearchHit]:
    # RRF logic
    scores: dict[str, float] = {}
    for ranking in rankings:
        for hit in ranking:
            scores[hit.item_id] = scores.get(hit.item_id, 0.0) + 1 / (k + hit.rank)

    ordered = sorted(scores.items(), key=lambda entry: (-entry[1], entry[0]))
    return [
        SearchHit(document_id, score, rank)
        for rank, (document_id, score) in enumerate(ordered, start=1)
    ]
