# Alder Fieldworks Support Lab

This local chat demo shows how **Retrieval-Augmented Generation (RAG)** supplies a language model with company-specific information. Alder Fieldworks is fictional. Its product guide and support policies are included in [the knowledge base](backend/knowledge/).

## Run locally

Use Python 3.11 or newer and a modern browser. From the project root, create and activate a virtual environment.

macOS or Linux

```sh
python3.11 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run `.\.venv\Scripts\python.exe` in place of `python` below.

```sh
python -m pip install -r requirements.txt
python -m backend.main
```

Open **http://127.0.0.1:8000**. The server listens on loopback. Use `python -m backend.main --port 8001` to change ports. The first **With RAG** request downloads Chroma's MiniLM embedding model if it is missing from the local cache. Chroma also saves the document embeddings under `data/chroma/` and reuses them on subsequent runs.

## Demonstrate the algorithm

1. In **Before RAG**, click **Warranty period**. The preview reports that company information is unavailable. Expand **Model input** to see the general system instruction and the question.
2. Click **With RAG**. The app replays the same question and adds the top-ranked passages to the system message. The first source, **TrailTag warranty**, says **18 months**. The preview quotes that passage with citation `[1]`.
3. Click **Recording offline**. The first source, **Offline recording**, explains that the TrailTag stores **14 days** of samples. It ranks third in BM25 and first in Chroma. Fusion moves it to first overall.
4. Use **Inspect input** on any reply to revisit its sources and the exact messages sent to the adapter.

The example buttons and typed questions use the same API. Each turn uses the current question. The browser displays previous turns for comparison.

## Implementation

- [Knowledge ingestion](backend/retrieval/knowledge.py) turns each level-two Markdown section into a passage with a stable ID.
- [BM25](backend/retrieval/bm25.py) is handwritten Python. It ranks passages by term matches after the chat pipeline removes common question words.
- [ChromaDB](backend/retrieval/chroma_index.py) handles vector persistence, MiniLM embeddings, and cosine similarity. Both rankers index the same passages.
- [Reciprocal rank fusion](backend/retrieval/rrf.py) is handwritten Python. Each list contributes `1 / (60 + rank)` per passage, using one-based ranks. The pipeline takes up to five hits from each ranker, sums contributions, and sends the three highest fused results as context. A missing rank contributes zero. RRF combines ranks across the two different score scales.
- [Prompt assembly](backend/rag.py) sends the same base system instruction and user question in either mode. **With RAG** appends numbered excerpts and citation instructions. The inspector shows which input ranks contributed to each passage and its fused score.
- [Local model adapter](backend/model.py) is the connection point. Implement `generate(messages)` to pass the role-tagged messages to your local generator and return its answer. It currently returns `None`, which selects a clearly labeled preview. The baseline preview reports missing company context. The RAG preview quotes the first retrieved passage, or reports that no passage was found.

The server uses Python's standard library. The frontend uses plain HTML, CSS, and JavaScript.

## Tests and sample output

```sh
python -m unittest discover -s tests -v
```

The tests cover RRF math, isolation between modes, the model adapter boundary, and real BM25 and Chroma retrieval for the examples, a semantic-only match, and an out-of-domain query. The integration test can download the embedding model on its first run.

Try the same pipeline over HTTP while the server is running:

```sh
curl -s http://127.0.0.1:8000/api/chat -H 'Content-Type: application/json' \
  -d '{"query":"How long is the TrailTag warranty?","mode":"rag"}'
```

Representative fields from that response:

```json
{
  "mode": "rag",
  "status": "preview",
  "answer": "The TrailTag T4 has an 18-month limited warranty that starts on the date of purchase. It covers manufacturing defects. Accidental damage and lost devices are excluded. Keep your order confirmation to open a warranty claim. [1]"
}
```

The full response includes the question, ranked `sources`, and the adapter's `messages`. Change `"rag"` to `"pre"` to get the baseline with an empty source list. Questions may contain up to 2,000 characters.

## Limitations

The small corpus uses a fixed passage size driven by section headings. Chroma candidates below 0.25 cosine similarity are dropped, and any nonzero BM25 match can enter fusion. Rankings are therefore evidence candidates, and a loosely related passage may still surface. The demo processes questions independently. The local generation connection is pending, so the previews demonstrate retrieval and prompt construction without measuring language-model answer quality.

## Recorded demo

The walkthrough shows both example questions running in the browser and explains the rankings, prompt assembly, and limitations. [Watch the recorded demo](docs/alder-fieldworks-demo.mp4).
