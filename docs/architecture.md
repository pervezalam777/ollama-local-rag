# Local AI Architecture Notes

## Why Use Local Embeddings?
Local embedding models convert text into dense numerical vectors on your own machine without sending sensitive documents to external cloud APIs.

## Recommended Pipeline
1. Split documents into overlapping chunks (400-600 characters).
2. Generate vectors via Ollama's `/api/embed` endpoint.
3. Rank chunks with cosine similarity and pass the top matches to a local chat model via `/api/chat`.
