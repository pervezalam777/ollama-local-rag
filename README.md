# Local RAG with Ollama Embeddings & Local LLM

A minimal, zero-dependency (uses Python standard library + `requests`) Retrieval-Augmented Generation (RAG) starter project powered completely locally by Ollama.

## Prerequisites

1. Install Ollama and ensure the service is running (`ollama serve`).
2. Pull an embedding model and a chat/LLM model:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.2
   ```
3. Install Python dependency:
   ```bash
   pip install -r requirements.txt
   ```

## Project Structure

- `rag.py` — Main script that embeds documents from `docs/`, finds the top relevant chunks via cosine similarity, and generates an answer using a local LLM.
- `api.py` — FastAPI REST API wrapping the same pipeline (see [REST API](#rest-api)).
- `docs/` — Sample markdown/text knowledge base files. Drop your own `.txt` or `.md` files here.
- `requirements.txt` — Python dependencies.

## Usage

Run an interactive question-answering session:
```bash
python rag.py
```

Or pass a single question directly:
```bash
python rag.py "What is the refund policy?"
```

You can override the default models using environment variables:
```bash
EMBED_MODEL=mxbai-embed-large LLM_MODEL=qwen2.5 python rag.py
```

## REST API

A FastAPI server exposing the same RAG pipeline over HTTP. The document index is built once at server startup — restart the server after changing files in `docs/`.

Start the server:
```bash
python api.py
# or
uvicorn api:app --reload
```

Interactive Swagger docs are available at http://127.0.0.1:8000/docs.

### Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Server status, indexed chunk count, and whether Ollama is reachable |
| `/search` | POST | Retrieve top-k chunks (embeddings only, no LLM call — fast) |
| `/ask` | POST | Full RAG: retrieve chunks and generate a grounded answer |

### Examples

```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "refund policy", "top_k": 2}'

curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the refund policy?"}'
```

`top_k` is optional on both POST endpoints (defaults to the `TOP_K` environment variable, 1–20). The same environment variables as the CLI (`EMBED_MODEL`, `LLM_MODEL`, `OLLAMA_BASE_URL`, `TOP_K`) apply to the server.

### Hybrid search (BM25 + embeddings)

Both `/search` and `/ask` accept an optional `method` field:

| `method` | Retrieval |
|---|---|
| `hybrid` (default) | A chunk is returned only if **both** BM25 and embedding search rank it in their top-k. If the two disagree completely, falls back to the union so results are never empty. |
| `embedding` | Cosine similarity only (the original behavior). |
| `bm25` | Lexical keyword ranking only (via `rank_bm25`). |

Requiring agreement between a lexical and a semantic retriever reduces hallucination-inducing context: BM25 catches exact keywords embeddings may blur, and embeddings catch paraphrases BM25 misses.

```bash
# Default: hybrid
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "refund 30 days digital licenses"}'

# Single-method, for comparison/debugging
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "refund policy", "method": "bm25", "top_k": 1}'
```

Hybrid results carry extra fields on each match: `emb_score`, `bm25_score`, and `matched_by` (`"both"` when the two retrievers agreed, `"fallback"` when the intersection was empty).

### Sample knowledge base

`docs/` ships with a sample corpus so both retrievers have something to rank. Delete or replace these files with your own — the loader picks up any `.txt`/`.md` file recursively.

| Area | Files |
|---|---|
| Company policies | `policies.md` (refunds, support hours), `shipping_returns.md` (return window, restocking fee), `data_privacy.md` (retention, GDPR, DPA), `access_control.md` (MFA, RBAC, audit logs), `sla.md` (uptime, support tiers) |
| Technology practices | `architecture.md` (local embeddings overview), `vector_search.md` (BM25 + hybrid search internals), `coding_standards.md` (review, linting, branching), `deployment.md` (blue-green, canary, feature flags), `incident_response.md` (severity, on-call, postmortems), `api_design.md` (REST conventions, rate limiting, idempotency) |

Example queries that show each retriever working:

```bash
# BM25 shines on exact/rare terms ("restocking fee" appears in one file only)
curl -X POST http://127.0.0.1:8000/search -H "Content-Type: application/json" \
  -d '{"query": "restocking fee opened electronics", "method": "bm25", "top_k": 3}'

# Embeddings shine on paraphrase with zero keyword overlap
curl -X POST http://127.0.0.1:8000/search -H "Content-Type: application/json" \
  -d '{"query": "how long until I get my money back", "method": "embedding", "top_k": 3}'

# Hybrid requires both retrievers to agree
curl -X POST http://127.0.0.1:8000/search -H "Content-Type: application/json" \
  -d '{"query": "what happens when I exceed the rate limit", "method": "hybrid", "top_k": 3}'
```
