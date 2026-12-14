"""REST API for the local RAG pipeline.

Run with:  python api.py   or   uvicorn api:app --reload
Interactive docs: http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
from typing import Literal

import requests
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from rank_bm25 import BM25Okapi

import rag

# Indexes built once at startup; populated by the lifespan handler below.
# BM25_INDEX scores are positionally aligned with INDEX, so they must always
# be built from the same ordered record list and replaced together.
INDEX: list[dict] = []
BM25_INDEX: BM25Okapi | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global INDEX, BM25_INDEX
    print(f"Loading documents from {rag.DOCS_DIR}...")
    records = rag.load_documents(rag.DOCS_DIR)
    if not records:
        print("No .txt or .md documents found in docs/. Query endpoints will return 503.")
        INDEX, BM25_INDEX = [], None
    else:
        print(f"Embedding {len(records)} chunks using '{rag.EMBED_MODEL}'...")
        INDEX = rag.build_index(records)
        BM25_INDEX = rag.build_bm25_index(INDEX)
        print(f"Ready! Using LLM '{rag.LLM_MODEL}'.")
    yield
    INDEX, BM25_INDEX = [], None


app = FastAPI(
    title="Local RAG API",
    description="Query a local knowledge base via Ollama embeddings and a local LLM.",
    version="1.0.0",
    lifespan=lifespan,
)


class Query(BaseModel):
    query: str = Field(min_length=1, description="The question or search text.")
    top_k: int | None = Field(default=None, ge=1, le=20, description="Chunks each retriever contributes; defaults to TOP_K env var.")
    method: Literal["hybrid", "embedding", "bm25"] = Field(default="hybrid", description="'hybrid' intersects BM25 and embedding top-k (falls back to union if empty); 'embedding' and 'bm25' use a single retriever.")


class Match(BaseModel):
    source: str
    chunk_id: int
    score: float
    text: str
    emb_score: float | None = None
    bm25_score: float | None = None
    matched_by: str | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[Match]


def _require_index() -> list[dict]:
    if not INDEX:
        raise HTTPException(status_code=503, detail="No documents indexed. Add .txt or .md files to docs/ and restart the server.")
    return INDEX


def _retrieve(query: Query) -> list[dict]:
    """Run retrieval per the requested method, translating Ollama failures
    into a 502. BM25 is local and cannot fail this way."""
    index = _require_index()
    top_k = query.top_k if query.top_k is not None else rag.TOP_K
    if query.method == "bm25":
        assert BM25_INDEX is not None  # guaranteed by _require_index
        return rag.bm25_retrieve(query.query, index, BM25_INDEX, top_k=top_k)
    try:
        if query.method == "embedding":
            return rag.retrieve(query.query, index, top_k=top_k)
        assert BM25_INDEX is not None  # guaranteed by _require_index
        return rag.hybrid_retrieve(query.query, index, BM25_INDEX, top_k=top_k)
    except requests.exceptions.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Ollama request failed: {exc}") from exc


@app.get("/health")
def health() -> dict:
    ollama_ok = False
    try:
        r = requests.get(f"{rag.OLLAMA_BASE_URL}/api/tags", timeout=5)
        ollama_ok = r.status_code == 200
    except requests.exceptions.RequestException:
        pass
    return {"status": "ok", "indexed_chunks": len(INDEX), "ollama": ollama_ok}


@app.post("/search", response_model=list[Match])
def search(q: Query) -> list[Match]:
    return [Match(**m) for m in _retrieve(q)]


@app.post("/ask", response_model=AskResponse)
def ask(q: Query) -> AskResponse:
    matches = _retrieve(q)
    try:
        answer = rag.ask_llm(q.query, matches)
    except requests.exceptions.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Ollama request failed: {exc}") from exc
    return AskResponse(answer=answer, sources=[Match(**m) for m in matches])


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)