import json
import math
import os
import re
import sys
from pathlib import Path
import requests
from rank_bm25 import BM25Okapi

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
DOCS_DIR = Path(__file__).parent / "docs"
TOP_K = int(os.getenv("TOP_K", "3"))


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping character chunks."""
    chunks = []
    start = 0
    text = text.strip()
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start += chunk_size - overlap
    return [c for c in chunks if c]


def load_documents(docs_dir: Path) -> list[dict]:
    """Load and chunk all .txt and .md files in docs_dir."""
    records = []
    if not docs_dir.exists():
        return records
    for path in sorted(docs_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".txt", ".md"}:
            content = path.read_text(encoding="utf-8")
            for idx, chunk in enumerate(chunk_text(content)):
                records.append({
                    "source": path.name,
                    "chunk_id": idx,
                    "text": chunk,
                })
    return records


def get_embeddings(texts: list[str], model: str = EMBED_MODEL) -> list[list[float]]:
    """Call Ollama /api/embed endpoint for a batch of texts."""
    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={"model": model, "input": texts},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["embeddings"]


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def build_index(records: list[dict]) -> list[dict]:
    """Attach embedding vectors to each document chunk."""
    if not records:
        return []
    texts = [r["text"] for r in records]
    vectors = get_embeddings(texts)
    for record, vec in zip(records, vectors):
        record["embedding"] = vec
    return records


def retrieve(query: str, index: list[dict], top_k: int = TOP_K) -> list[dict]:
    """Return top_k most relevant chunks for the query."""
    query_vec = get_embeddings([query])[0]
    scored = []
    for item in index:
        score = cosine_similarity(query_vec, item["embedding"])
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"score": round(s, 4), **item} for s, item in scored[:top_k]]


def tokenize(text: str) -> list[str]:
    """Lowercase word tokenization shared by the BM25 corpus and queries.

    The same function must be used for both; mismatched tokenization silently
    degrades BM25 scores.
    """
    return re.findall(r"[a-z0-9]+", text.lower())


def build_bm25_index(records: list[dict]) -> BM25Okapi:
    """Build a BM25Okapi index over the same ordered record list as the
    embedding index. rank_bm25 returns scores positionally aligned with the
    corpus, so callers must keep BM25 index and embedding index in the same
    order."""
    if not records:
        raise ValueError("Cannot build a BM25 index from zero records.")
    return BM25Okapi([tokenize(r["text"]) for r in records])


def bm25_retrieve(query: str, index: list[dict], bm25: BM25Okapi, top_k: int = TOP_K) -> list[dict]:
    """Return top_k chunks ranked by BM25 lexical score."""
    scores = bm25.get_scores(tokenize(query))
    order = sorted(range(len(index)), key=lambda i: float(scores[i]), reverse=True)[:top_k]
    return [{"score": round(float(scores[i]), 4), **index[i]} for i in order]


def hybrid_retrieve(query: str, index: list[dict], bm25: BM25Okapi, top_k: int = TOP_K) -> list[dict]:
    """Intersect embedding and BM25 top-k sets: a chunk is returned only if
    both retrievers rank it in their top_k. If the intersection is empty,
    fall back to the union so the request still returns context. Final results
    are ordered by embedding cosine score."""
    query_vec = get_embeddings([query])[0]
    emb_scores = [cosine_similarity(query_vec, r["embedding"]) for r in index]
    emb_order = sorted(range(len(index)), key=lambda i: emb_scores[i], reverse=True)[:top_k]
    emb_pos = set(emb_order)

    bm25_scores = bm25.get_scores(tokenize(query))
    bm25_order = sorted(range(len(index)), key=lambda i: float(bm25_scores[i]), reverse=True)[:top_k]
    bm25_pos = set(bm25_order)

    if emb_pos & bm25_pos:
        final_pos = emb_pos & bm25_pos
        matched_by = "both"
    else:
        final_pos = emb_pos | bm25_pos
        matched_by = "fallback"

    ordered = sorted(final_pos, key=lambda i: emb_scores[i], reverse=True)
    return [
        {
            "score": round(emb_scores[i], 4),
            "emb_score": round(emb_scores[i], 4),
            "bm25_score": round(float(bm25_scores[i]), 4),
            "matched_by": matched_by,
            **index[i],
        }
        for i in ordered
    ]


def ask_llm(query: str, contexts: list[dict], model: str = LLM_MODEL) -> str:
    """Generate an answer using Ollama /api/chat grounded in retrieved context."""
    context_block = "\n\n".join(
        f"[Source: {c['source']} | Score: {c['score']}]\n{c['text']}"
        for c in contexts
    )
    system_prompt = (
        "You are a helpful local assistant. Answer the user's question strictly "
        "using the provided context. If the answer is not in the context, say so clearly."
    )
    user_prompt = f"Context:\n{context_block}\n\nQuestion: {query}"

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def main():
    print(f"Loading documents from {DOCS_DIR}...")
    records = load_documents(DOCS_DIR)
    if not records:
        print("No .txt or .md documents found in docs/. Add files and try again.")
        sys.exit(1)

    print(f"Embedding {len(records)} chunks using '{EMBED_MODEL}'...")
    index = build_index(records)
    print(f"Ready! Using LLM '{LLM_MODEL}'.\n")

    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        matches = retrieve(question, index)
        answer = ask_llm(question, matches)
        print(f"Answer:\n{answer}")
        return

    while True:
        try:
            question = input("Ask a question (or 'exit'): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not question or question.lower() in {"exit", "quit"}:
            break
        matches = retrieve(question, index)
        print("\nTop matches:")
        for m in matches:
            print(f"  - {m['source']} (score: {m['score']})")
        answer = ask_llm(question, matches)
        print(f"\nAnswer:\n{answer}\n")


if __name__ == "__main__":
    main()
