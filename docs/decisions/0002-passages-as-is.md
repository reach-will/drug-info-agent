# 0002: Use FDARxBench's passages as they are

**Status:** accepted, 2026-12-13

## Context

RAG projects often compare ways of splitting documents into chunks.

## Decision

Search uses FDARxBench's own passages, unchanged. No chunking experiments.

## Why

Gold passages are identified by their number inside a drug label. Any new
split would break that mapping, and every score would then depend on how
gold answers were re-mapped. Keeping the passages keeps scores exact and
comparable with the paper.

## Considered

- **Re-chunking with gold re-mapped by text overlap:** possible, but adds
  a source of error to every result, for a question the paper doesn't ask.
