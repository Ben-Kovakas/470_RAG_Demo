# Ragged Rocks Trailside Help

This local chat demo shows how **Retrieval-Augmented Generation (RAG)** supplies a language model with company-specific information. Ragged Rocks is fictional. Its product guide and support policies are included in [the knowledge base](backend/knowledge/).

**Algorithm:** Retrieval-Augmented Generation (hybrid BM25 + vector retrieval with Reciprocal Rank Fusion)

## Problem, input, and output

- **Problem** — A language model knows nothing about a company's private documents, so it cannot answer questions such as "How long is the TrailTag warranty?" correctly. RAG gives the model evidence by retrieving relevant passages at question time and including them with the question.
- **Input** — A natural-language question (up to 2,000 characters) and the fictional Ragged Rocks knowledge base in [backend/knowledge/](backend/knowledge/), split into passages by level-two Markdown heading.
- **Output** — A generated answer with passage citations such as `[1]`, the selected passages with their BM25 and Chroma ranks and fused scores, and the exact messages sent to the model. The **Before RAG** mode answers the same question without retrieval, so the two answers can be compared.

## Requirements

- **Language** — Python 3.12. The backend server uses the standard library. The frontend is plain HTML, CSS, and JavaScript.
- **Python dependency** — ChromaDB 1.5.9, pinned in [requirements.txt](requirements.txt).
- **Local model runtime** — [Ollama](https://ollama.com/download) with the `qwen2.5:7b` model (about 4.7 GB). No account or API key is needed.
- **Other** — Git, a modern web browser, and a one-time internet connection to install dependencies and download the chat and embedding models.
- **Platforms** — macOS, Linux, or Windows (64-bit x86). Commands for each are below.

## Run locally

### 1. Get the project

Install Git and Python 3.12. On Windows, choose the 64-bit x86 installer so ChromaDB can use its published Windows wheel. Use a modern browser and plan for a one-time internet connection to install dependencies and download the models. [Python downloads](https://www.python.org/downloads/)

```sh
git clone https://github.com/Ben-Kovakas/470_RAG_Demo.git
cd 470_RAG_Demo
```

If you already cloned the project, run `git pull --ff-only origin main` from your local `main` branch to get the current version.

### 2. Start Ollama and download the chat model

- **macOS or Windows** — Install Ollama and open the app. Use a new Terminal or PowerShell window for the commands below. [Ollama downloads](https://ollama.com/download)
- **Linux** — Install Ollama. If it isn't already running as a service, run `ollama serve` in a separate terminal and leave it running. [Ollama for Linux](https://docs.ollama.com/linux)

In your project terminal, check that the server responds, download the default model, and send it a test prompt. The model download is about 4.7 GB. Local generation runs without an account or API key. [Qwen2.5 7B model](https://ollama.com/library/qwen2.5:7b) · [Ollama quickstart](https://docs.ollama.com/quickstart)

```sh
ollama list
ollama pull qwen2.5:7b
ollama run qwen2.5:7b "Reply with the word Ready."
```

If `ollama list` cannot connect, start Ollama or run `ollama serve` in a separate terminal and retry. The app uses Ollama's default address, `127.0.0.1:11434`.

### 3. Install the Python dependency and start the app

Run these commands from the `470_RAG_Demo` directory. On Ubuntu or Debian, install the venv package that matches your Python version if `venv` is missing.

**macOS or Linux**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m backend.main
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.main
```

The requirements file pins ChromaDB to **1.5.9**. Pip installs its dependencies automatically. Ollama runs as a separate process and the adapter calls it using Python's standard library. [ChromaDB release](https://pypi.org/project/chromadb/1.5.9/)

Keep the Python terminal open and go to **http://127.0.0.1:8000**. Stop the Python app with **Ctrl+C**. The first **With RAG** request downloads Chroma's MiniLM embedding model if needed and builds a local index under `data/chroma/`. Keep internet access available until that request finishes.

### Troubleshooting

- **Ollama unavailable** — Check `ollama list` and `ollama run qwen2.5:7b "Reply with the word Ready."` in a separate terminal. Pull the model if it is missing.
- **The page shows Model placeholder or Preview** — Stop any older Python server and restart it from this checkout. For live replies, clear the preview setting with `unset RAG_PREVIEW` on macOS/Linux or `Remove-Item Env:RAG_PREVIEW -ErrorAction SilentlyContinue` in PowerShell.
- **Port 8000 is in use** — Stop the old Python server or append `--port 8001` to the launch command and open **http://127.0.0.1:8001**.

Set `OLLAMA_MODEL` in the app terminal before launching to use a different downloaded local chat model. For excerpt-based previews, start the app with `RAG_PREVIEW=1` set in that terminal.

## Demonstrate the algorithm

1. Click **Warranty period** to generate both answers. In **Before RAG**, the model receives the question without company passages. Click **Inspect input** beneath that answer and expand **Exact model input** to see the general system instruction and the question.
2. Compare the **With RAG** answer. Its system message includes the top-ranked passages. The first source, **TrailTag warranty**, says **18 months**. The model should answer with the warranty period and cite passage `[1]`.
3. Click **Recording offline**. The first source, **Offline recording**, explains that the TrailTag stores **14 days** of samples. It ranks third in BM25 and first in Chroma. Fusion moves it to first overall.
4. Use **Inspect input** on any completed reply to revisit its sources and the exact messages sent to the adapter.

The example buttons and typed questions use the same API. Each turn uses the current question. The browser displays previous turns for comparison.

## Implementation

- [Knowledge ingestion](backend/retrieval/knowledge.py) turns each level-two Markdown section into a passage with a stable ID.
- [BM25](backend/retrieval/bm25.py) is handwritten Python. It ranks passages by term matches after the chat pipeline removes common question words.
- [ChromaDB](backend/retrieval/chroma_index.py) handles vector persistence, MiniLM embeddings, and cosine similarity. Both rankers index the same passages.
- [Reciprocal rank fusion](backend/retrieval/rrf.py) is handwritten Python. Each list contributes `1 / (60 + rank)` per passage, using one-based ranks. The pipeline takes up to five hits from each ranker, sums contributions, and sends the three highest fused results as context. A missing rank contributes zero. RRF combines ranks across the two different score scales.
- [Prompt assembly](backend/rag.py) sends the same base system instruction and user question in either mode. **With RAG** appends numbered excerpts and citation instructions. The inspector shows which input ranks contributed to each passage and its fused score.
- The adapter sends the prepared messages to Ollama's local chat API. Both modes use the same model and generation settings. [Local model adapter](backend/model.py)

The server uses Python's standard library. The frontend uses plain HTML, CSS, and JavaScript.

## Tests and sample output

**macOS or Linux**

```sh
.venv/bin/python -m pip check
.venv/bin/python -m unittest discover -s tests -v
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover the Ollama request and errors with a mocked connection, isolation between modes, RRF math, and real BM25 and Chroma retrieval. They run without starting Ollama. The integration test can download the embedding model on its first run.

To try the same pipeline over HTTP while the server is running, send a request in a second terminal.

**macOS or Linux**

```sh
curl -s http://127.0.0.1:8000/api/chat -H 'Content-Type: application/json' \
  -d '{"query":"How long is the TrailTag warranty?","mode":"rag"}'
```

**Windows PowerShell**

```powershell
$body = @{ query = 'How long is the TrailTag warranty?'; mode = 'rag' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/chat' -Method Post -ContentType 'application/json' -Body $body
```

The response includes these fields.

```json
{
  "mode": "rag",
  "status": "generated",
  "answer": "The TrailTag T4 has an 18-month limited warranty starting on the date of purchase [1]."
}
```

The full response includes the question, ranked `sources`, and the adapter's `messages`. Change `"rag"` to `"pre"` to get the baseline with an empty source list. Questions may contain up to 2,000 characters.

## Limitations

The small corpus uses a fixed passage size driven by section headings. Chroma candidates below 0.25 cosine similarity are dropped, and any nonzero BM25 match can enter fusion. Rankings are therefore evidence candidates, and a loosely related passage may still surface. The demo processes questions independently. Generated answers and citations can still be incorrect. The context inspector shows the passages available to the model.
