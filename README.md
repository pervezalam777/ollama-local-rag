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
