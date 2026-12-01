# 470_RAG_Demo

A skeleton for a locally hosted, single-page RAG search application.

- `frontend/`: plain HTML, CSS, and JavaScript search page.
- `backend/`: Python HTTP server, JSON API, and RAG integration point.
- `pyproject.toml`: Python version and runtime dependency declaration.
- `requirements.txt`: pip-compatible dependency file (currently no external packages).

## Run locally

Install Python 3.11 or newer. From the project root:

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

The skeleton has no third-party dependencies, API keys, Node.js requirement, or external service requirement. The server serves both the page and API from the same origin and listens only on the local machine. It is a development server, intended for this local demo.

## API

- `GET /api/health`: server health and RAG configuration status.
- `POST /api/search`: accepts `{"query": "Your question"}` as `application/json` and returns `query`, `status`, `answer`, and `sources`.

Search currently returns `status: "not_configured"` and an empty source list. No retrieval or LLM call is performed yet. Replace `backend/rag.py` as the document sources, retrieval approach, and model are selected. The query limit is 2,000 characters and the request body limit is 16 KiB.

## Next steps

Choose document ingestion, embeddings/vector storage, and answer generation, then implement them behind `backend/rag.py`. Add third-party dependencies to both dependency declarations when that stack is chosen and lock their resolved versions. Keep credentials in an ignored `.env` file; the skeleton does not load `.env` automatically.
