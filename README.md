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
