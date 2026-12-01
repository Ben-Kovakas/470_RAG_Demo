"""Handwritten BM25 ranking for a small in-memory corpus."""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable

from .models import Document, SearchHit, rank_scores, validate_documents

WORD = re.compile(r"[^\W_]+")


def tokenize(text: str) -> list[str]:
    return WORD.findall(unicodedata.normalize("NFKC", text).casefold())


class BM25Index:
    def __init__(
        self, documents: Iterable[Document], *, k1: float = 1.2, b: float = 0.75
    ) -> None:
        if not math.isfinite(k1) or k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("BM25 requires finite k1 > 0 and 0 <= b <= 1.")

        self.documents = validate_documents(documents)
        self._k1 = k1
        tokens = [tokenize(document.text) for document in self.documents]
        self._term_counts = [Counter(words) for words in tokens]
        size = len(tokens)
        document_frequency = Counter(
            term for counts in self._term_counts for term in counts
        )
        self._idf = {
            term: math.log1p((size - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in document_frequency.items()
        }
        average_length = (sum(map(len, tokens)) / size if size else 0.0) or 1.0
        self._length_norms = [
            k1 * (1 - b + b * len(words) / average_length) for words in tokens
        ]

    def rank(self, query: str) -> list[SearchHit]:
        """Score every document, with zero for documents without matching terms."""
        query_terms = dict.fromkeys(tokenize(query))
        weighted_terms = [
            (term, self._idf[term]) for term in query_terms if term in self._idf
        ]
        scores = []
        for counts, length_norm in zip(self._term_counts, self._length_norms):
            score = 0.0
            for term, idf in weighted_terms:
                frequency = counts[term]
                if frequency:
                    score += idf * frequency * (self._k1 + 1) / (frequency + length_norm)
            scores.append(score)
        return rank_scores(self.documents, scores)
