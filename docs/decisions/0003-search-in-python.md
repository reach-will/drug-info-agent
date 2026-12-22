# 0003: Run search in Python with numpy

**Status:** accepted, 2026-12-14. Reasons corrected 2026-12-21: pgvector
can search exactly too.

## Context

Dense search needs vectors for 32,252 passages, about 50 MB. Search must
serve both the experiments and the agent.

## Decision

Search runs in Python: [bm25s](https://github.com/xhluca/bm25s) for BM25,
sentence-transformers for embeddings, and numpy for comparing vectors,
with vectors cached as files. Postgres holds only the openFDA tables.

## Why

- At this size numpy compares a question with every passage exactly, in
  milliseconds. The experiments need no database running.
- BM25 already runs in Python. Postgres's built-in text search isn't BM25:
  its ranking
  [uses no global information](https://www.postgresql.org/docs/current/textsearch-controls.html#TEXTSEARCH-RANKING),
  such as how rare a word is across all passages. Keeping dense search in
  Python too keeps hybrid search in one place.
- The experiments and the agent use the same search code.

## Considered

- **pgvector:** [exact by default](https://github.com/pgvector/pgvector#indexing),
  so it should find the same passages as numpy. An optional index makes it
  faster but approximate, which can lower recall. At this size it would
  add a database to search without better results. It would matter with
  millions of vectors, changing data or SQL filters combined with search.
  The Postgres image chosen in [0006](0006-postgres-in-docker.md) includes
  it, so the door stays open. A possible last step: a pgvector backend
  with a test that it returns the same results as numpy.
