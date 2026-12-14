# Vector Search & Embeddings

## How Embedding Search Works
Embedding models map text to dense numerical vectors so that semantically similar text lands close together in high-dimensional space. Similarity is measured with cosine distance: documents about refunds and money-back promises score high together even when they share no exact words. This is why embedding search catches paraphrases that keyword search misses.

## Hybrid Search: BM25 Plus Vectors
BM25 is a lexical ranking function based on term frequency and inverse document frequency (IDF). It excels at exact keywords, rare identifiers, and error codes but fails on paraphrase. Combining both retrievers by intersection reduces hallucination: a chunk must satisfy the lexical method and the semantic method before it reaches the generator. When the two disagree completely, the system falls back to the union of top results.

## Chunking Trade-offs
Chunks of 400 to 600 characters with 100 characters of overlap balance retrieval precision against context completeness. Chunks that are too small lose surrounding context; chunks that are too large dilute the embedding and bury the relevant sentence. Overlap prevents answers that straddle a chunk boundary from being split in half.