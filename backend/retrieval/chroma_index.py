"""Local semantic ranking backed by a persistent Chroma collection."""

import hashlib
import json
from collections.abc import Iterable, Sequence
from pathlib import Path

from .models import Document, SearchHit, rank_scores, validate_documents

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "chroma"
INDEX_VERSION = "minilm-cosine-v1"


def collection_name(documents: Sequence[Document]) -> str:
    # Collection naming logic
    # Python's json and hashlib produce a stable fingerprint for the corpus.
    entries = sorted((document.item_id, document.text) for document in documents)
    payload = json.dumps(entries, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return f"{INDEX_VERSION}-{digest}"


class ChromaIndex:
    def __init__(
        self, documents: Iterable[Document], *, path: Path | str = DEFAULT_DB_PATH
    ) -> None:
        import chromadb
        from chromadb.config import Settings
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self.documents = validate_documents(documents)
        # ChromaDB persists the index. Python's pathlib resolves its on-disk path.
        client = chromadb.PersistentClient(
            path=str(Path(path).resolve()),
            settings=Settings(anonymized_telemetry=False),
        )
        # ChromaDB's default MiniLM embedding function and cosine index power semantic search.
        self._collection = client.get_or_create_collection(
            name=collection_name(self.documents),
            embedding_function=DefaultEmbeddingFunction(),
            configuration={"hnsw": {"space": "cosine"}},
        )
        # ChromaDB reports the number of stored passages and its batch-size limit.
        if self._collection.count() != len(self.documents):
            self._index_missing(min(128, client.get_max_batch_size()))

    def _index_missing(self, batch_size: int) -> None:
        # Missing-passage indexing logic
        for start in range(0, len(self.documents), batch_size):
            batch = self.documents[start : start + batch_size]
            ids = [document.item_id for document in batch]
            # ChromaDB looks up IDs already stored in the collection.
            indexed = set(self._collection.get(ids=ids, include=[])["ids"])
            missing = [document for document in batch if document.item_id not in indexed]
            if missing:
                # ChromaDB embeds and stores the missing passages.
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

        # ChromaDB embeds the query and returns passages with cosine distances.
        results = self._collection.query(
            query_texts=[query],
            n_results=len(self.documents),
            include=["distances"],
        )
        distances = results["distances"]
        if distances is None:
            raise RuntimeError("Chroma did not return cosine distances.")
        # Cosine distance-to-similarity logic
        similarities = {
            item_id: 1.0 - distance
            for item_id, distance in zip(results["ids"][0], distances[0], strict=True)
        }
        if not all(document.item_id in similarities for document in self.documents):
            raise RuntimeError("Chroma did not return a score for every document.")
        return rank_scores(
            self.documents, (similarities[document.item_id] for document in self.documents)
        )
