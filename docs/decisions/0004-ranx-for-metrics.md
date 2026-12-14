# 0004: Score retrieval with ranx

**Status:** accepted, 2026-12-13

## Context

Retrieval needs recall@k, MRR and nDCG, paired significance tests, and
ways to fuse rankings (for hybrid search).

## Decision

Use [ranx](https://github.com/AmenRa/ranx) for all of them. Tests check it
on a hand-worked example.

## Why

- Metric code is easy to get subtly wrong (ties, missing results, several
  gold passages). ranx is a tested library used in research.
- It also does significance tests and fusion, so one library covers the
  whole study.

## Considered

- **Hand-written metrics:** good for learning, but a weaker result to show.
  The hand-worked test covers understanding instead.
- **DeepEval, Ragas:** aimed at LLM-judged answer quality, not search
  scored against gold passages.
