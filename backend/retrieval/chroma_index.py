"""Local semantic ranking backed by a persistent Chroma collection."""

import hashlib
import json
from collections.abc import Iterable, Sequence
from pathlib import Path

from .models import Document, SearchHit, rank_scores, validate_documents

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "chroma"
INDEX_VERSION = "minilm-cosine-v1"


def collection_name(documents: Sequence[Document]) -> str:
    # Reuse embeddings across runs for the same corpus, even if its order changes.
    entries = sorted((document.item_id, document.text) for document in documents)
    payload = json.dumps(entries, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return f"{INDEX_VERSION}-{digest}"


class ChromaIndex:
    def __init__(
        self, documents: Iterable[Document], *, path: Path | str = DEFAULT_DB_PATH
    ) -> None:
        # Chroma handles persistence, MiniLM embeddings, and cosine distance.
        import chromadb
        from chromadb.config import Settings
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self.documents = validate_documents(documents)
        client = chromadb.PersistentClient(
            path=str(Path(path).resolve()),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = client.get_or_create_collection(
            name=collection_name(self.documents),
            embedding_function=DefaultEmbeddingFunction(),
            configuration={"hnsw": {"space": "cosine"}},
        )
        if self._collection.count() != len(self.documents):
            self._index_missing(min(128, client.get_max_batch_size()))

    def _index_missing(self, batch_size: int) -> None:
        for start in range(0, len(self.documents), batch_size):
            batch = self.documents[start : start + batch_size]
            ids = [document.item_id for document in batch]
            indexed = set(self._collection.get(ids=ids, include=[])["ids"])
            missing = [document for document in batch if document.item_id not in indexed]
            if missing:
                self._collection.upsert(
                    ids=[document.item_id for document in missing],
                    documents=[document.text for document in missing],
                )

    def rank(self, query: str) -> list[SearchHit]:
        """Rank every indexed document by cosine similarity (higher is better)."""
        query = query.strip()
        if not query:
            raise ValueError("A semantic query must contain text.")
        if not self.documents:
            return []

        results = self._collection.query(
            query_texts=[query],
            n_results=len(self.documents),
            include=["distances"],
        )
        distances = results["distances"]
        if distances is None:
            raise RuntimeError("Chroma did not return cosine distances.")
        similarities = {
            item_id: 1.0 - distance
            for item_id, distance in zip(results["ids"][0], distances[0], strict=True)
        }
        if not all(document.item_id in similarities for document in self.documents):
            raise RuntimeError("Chroma did not return a score for every document.")
        return rank_scores(
            self.documents, (similarities[document.item_id] for document in self.documents)
        )
