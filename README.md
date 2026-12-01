# 470_RAG_Demo

A skeleton for a locally hosted, single-page RAG search application.

- `frontend/`: plain HTML, CSS, and JavaScript search page.
- `backend/`: Python HTTP server, JSON API, and retrieval code.
- `pyproject.toml`: Python version and runtime dependency declaration.
- `requirements.txt`: pip-compatible dependency file.

## Run locally

Use Python 3.11 (the version in `.python-version`). From the project root:

```sh
python -m venv .venv
```

Activate the environment:

macOS / Linux:
```sh
source .venv/bin/activate
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run `.venv\Scripts\python.exe` directly in place of `python` below.
On macOS/Linux, use `python3` for the first command if `python` is unavailable.

```sh
python -m pip install -r requirements.txt
python -m backend.main
```

Open **http://127.0.0.1:8000**. Stop with Ctrl+C.
For a different port, use `python -m backend.main --port 8001`.

The server listens only on the local machine and serves the page and API from the same origin. No API key or Node.js installation is needed.

## Try retrieval from the terminal

Use the included `menu_items.csv` to try both modes. For your own UTF-8 CSV, use
`item_id,item_name` or `id,name`, with a unique ID and a name for each item.
The name and optional `description` are searchable, and ties follow CSV order.

```sh
python -m backend.retrieval menu_items.csv "shrimp" --mode lexical
python -m backend.retrieval menu_items.csv "shrimp" --mode semantic
```

Both modes return one result per item with `item_id`, `score`, and a one-based `rank`. Higher scores rank first within each mode. Compare ranks across modes because the score scales differ.

- **Handwritten Python** handles CSV loading, tokenization, BM25 scoring, and tie-breaking. Lexical search runs without Chroma.
- **ChromaDB** persists embeddings and computes vector distances. It embeds documents and queries locally with its default ONNX MiniLM model. The first semantic run needs internet access to download the model. The code converts cosine distances to similarity scores.
- Chroma keeps a collection per distinct set of item IDs and text under the ignored `data/chroma/` directory. Reopening the same menu reuses its embeddings. Old collections remain on disk until you clean up that local cache.

## API

- `GET /api/health`: server health and RAG configuration status.
- `POST /api/search`: accepts `{"query": "Your question"}` as `application/json` and returns `query`, `status`, `answer`, and `sources`.

The HTTP search route still returns `status: "not_configured"` and an empty source list. The terminal commands exercise retrieval while the frontend API contract is pending. Answer generation is a separate step. The query limit for the HTTP route is 2,000 characters and the request body limit is 16 KiB.
