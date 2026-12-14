# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A minimal, fully local Retrieval-Augmented Generation (RAG) starter: embeds documents from `docs/` with Ollama, retrieves top chunks by cosine similarity, and answers with a local LLM. Two entry points share one pipeline: [rag.py](rag.py) (CLI) and [api.py](api.py) (FastAPI REST server). No tests, linter, or build system.

## Commands

Requires Ollama running locally (`ollama serve`) with both models pulled:

```bash
ollama pull nomic-embed-text   # embedding model
ollama pull llama3.2           # chat/LLM model
pip install -r requirements.txt
```

Run the CLI interactively:

```bash
python rag.py
```

Run the CLI with a single question as args:

```bash
python rag.py "What is the refund policy?"
```

Run the REST API (index builds on startup; restart to re-index after changing `docs/`):

```bash
python api.py                 # serves on 127.0.0.1:8000, Swagger UI at /docs
# or
uvicorn api:app --reload
```

Override models / tuning via environment variables (no .env loading — these must be set in the shell or by the caller):

| Variable | Default | Controls |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `LLM_MODEL` | `llama3.2` | Chat model |
| `TOP_K` | `3` | Number of chunks retrieved |

## Architecture

Everything is in [rag.py](rag.py); the pipeline is linear:

1. **Load & chunk** — `load_documents` recursively reads `.txt`/`.md` files from `docs/` and splits each into overlapping character chunks (`chunk_text`, 500 chars / 100 overlap). Chunks are plain dicts: `{source, chunk_id, text}`.
2. **Embed** — `build_index` sends all chunk texts as one batch to Ollama's `/api/embed` endpoint (`get_embeddings`) and attaches `embedding` vectors to each record.
3. **Retrieve** — `retrieve` embeds the query, scores every chunk with pure-Python `cosine_similarity`, and returns the top `TOP_K` sorted by score.
4. **Generate** — `ask_llm` calls Ollama's `/api/chat` (non-streaming) with a system prompt demanding answers strictly grounded in the context, and a user prompt containing the retrieved chunks labeled with source and score.

The index is rebuilt from scratch on every run (no persistence). `main()` runs either a one-shot question (argv) or an interactive REPL loop.

### REST API ([api.py](api.py))

Thin FastAPI wrapper that **imports** the pipeline functions from `rag.py` — the pipeline logic lives only in `rag.py`; don't duplicate it in `api.py`. The indexes are built once in the `lifespan` startup handler into module-level `INDEX` (embedding) and `BM25_INDEX` (keyword) (restart the server to re-index). Endpoints are sync `def` so FastAPI's threadpool absorbs the blocking `requests` calls: `GET /health` (probes Ollama `/api/tags`), `POST /search` (retrieval only), `POST /ask` (retrieve + generate). Requests use a Pydantic `Query` model (`query`, optional bounded `top_k`, `method: hybrid|embedding|bm25` defaulting to hybrid); Ollama failures surface as 502, an empty index as 503.

**Hybrid retrieval** (`rag.hybrid_retrieve`): a chunk is returned only if both `retrieve` (cosine) and `bm25_retrieve` rank it in their top-k; empty intersection falls back to the union (`matched_by: "fallback"`). Two silent-failure modes to respect:
- `BM25_INDEX` scores are positionally aligned with `INDEX` — both must be built from the same ordered record list and never reordered independently.
- One tokenizer (`rag.tokenize`, lowercase `[a-z0-9]+`) serves both the BM25 corpus and queries; changing it invalidates any index built with the old one.

When adding knowledge base content, drop `.txt`/`.md` files into `docs/` — no code changes needed. `docs/` ships with a sample corpus (company policies: refunds, shipping/returns, privacy, access control, SLA; technology practices: coding standards, deployment, incident response, API design, vector search) used to exercise both retrievers. BM25 ranking is only meaningful with enough documents for IDF to differentiate — with a 2-chunk corpus every term's idf is ~0; the sample corpus (~20 chunks) is the minimum size where BM25-vs-embedding differences are visible.