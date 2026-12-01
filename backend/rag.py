"""Integration point for future ingestion, retrieval, and answer generation."""


def search(query: str) -> dict:
    """Return an honest placeholder until the RAG pipeline is implemented."""
    return {
        "query": query,
        "status": "not_configured",
        "answer": "The app is connected. RAG retrieval and generation are not configured yet.",
        "sources": [],
    }
