"""Try either retrieval method from the terminal before wiring up the API."""

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path

from .bm25 import BM25Index
from .chroma_index import DEFAULT_DB_PATH, ChromaIndex
from .menu import load_menu

RESULT_LIMIT = 15


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("menu", type=Path, help="Menu CSV with ID and name columns")
    parser.add_argument("query")
    parser.add_argument("--mode", choices=["lexical", "semantic"], default="lexical")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()
    if not args.query.strip():
        parser.error("query cannot be blank")

    try:
        documents = load_menu(args.menu)
        if args.mode == "lexical":
            hits = BM25Index(documents).rank(args.query)
        else:
            hits = ChromaIndex(documents, path=args.db_path).rank(args.query)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    except ModuleNotFoundError as error:
        if error.name != "chromadb":
            raise
        parser.error("semantic search requires: python -m pip install -r requirements.txt")

    names_by_id = {document.item_id: document.name for document in documents}
    results = [
        {**asdict(hit), "item_name": names_by_id[hit.item_id]}
        for hit in hits[:RESULT_LIMIT]
    ]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
