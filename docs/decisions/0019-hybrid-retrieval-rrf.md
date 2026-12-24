# 0019: Use hybrid BM25 + dense retrieval with RRF

**Status:** accepted, 2026-12-23

## Context

Earlier `across_labels.py` experiments showed BM25 and dense search have
complementary strengths: with a drug-name filter, BM25 led on factual
passage hit@1 (`0.55` vs `0.52`) and MRR (`0.65` vs `0.63`), while dense
search led on hit@10 (`0.86` vs `0.85` filtered, `0.87` unfiltered).
However, the runtime agent (`agent.py`) used dense search only.

## Decision

Add [`hybrid.py`](../../src/drug_info_agent/hybrid.py) implementing
Reciprocal Rank Fusion (`rrf_fuse`, `fuse_runs`, and
`HybridPassageSearch`, default `k=60`). Benchmark `hybrid_all_labels` and
`hybrid_named_drugs_first` in
[`evals/search/across_labels.py`](../../evals/search/across_labels.py),
and switch [`agent.py`](../../src/drug_info_agent/agent.py) to
`HybridPassageSearch`.

## Why

On all 13,273 questions with drug-name filtering:
- **Factual passages:** Hybrid beat both BM25 and dense on hit@1 (`0.550`),
  hit@10 (`0.869`), and MRR@10 (`0.657`).
- **Multi-hop passages:** Hybrid beat dense by `+0.075` hit@1 (`0.637` vs
  `0.562`) and `+0.057` MRR@10 (`0.753` vs `0.696`), and beat both on
  hit@10 (`0.936`).
- RRF needs no score calibration between BM25 and cosine similarity and
  adds negligible latency over the existing dense query.

## Considered

**Adding a cross-encoder reranker** could further improve rank 1, but
hybrid RRF already closed the BM25-vs-dense gap with zero extra model
downloads or GPU memory. Defer reranking until an eval shows the need.
