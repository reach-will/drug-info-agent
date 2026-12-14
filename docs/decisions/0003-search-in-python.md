# 0003: Run search in Python with numpy, not a vector database

**Status:** accepted, 2026-12-14

## Context

Dense search needs vectors for 32,252 passages, about 50 MB. Search must
serve both the experiments and the agent.

## Decision

Search runs in Python: [bm25s](https://github.com/xhluca/bm25s) for BM25,
sentence-transformers for embeddings, and numpy for comparing vectors,
with vectors cached as files. Postgres holds only the openFDA tables.

## Why

- At this size numpy compares a question with every passage exactly, in
  milliseconds. A vector database's indexes are approximate, which would
  shift measured recall for no gain.
- BM25 has to live in Python anyway: Postgres's text search isn't BM25.
  Keeping dense search there too keeps hybrid search in one place.
- The experiments and the agent use the same search code.

## Considered

- **pgvector:** the Postgres image includes it, so the door stays open.
  It would matter with millions of vectors, changing data or SQL filters
  combined with search. A possible last step: a pgvector backend with a
  test that it returns the same results as numpy.
- **Qdrant, Chroma, Weaviate, Elasticsearch:** another service to run,
  for no gain at this size.
