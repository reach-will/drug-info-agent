# 0007: Use a free local embedding model as the baseline

**Status:** accepted, 2026-12-15

## Context

[Dense search](../../wiki/dense-search.md) needs an embedding model to
turn passages and questions into vectors. The model can run locally or
behind a paid API. The 32,252 passages are about 5.3 million tokens
(estimated from a sample, with the local model's tokenizer).

## Decision

Keep [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5),
running locally through sentence-transformers. The project doesn't pay for
embeddings. An API model can replace it if it scores higher on the same
questions by enough to justify the cost and the dependency.

## Why

- It is free, has no usage limits and works offline.
- It is already measured: across all drug labels it finds 0.77 of factual
  and 0.74 of multi-hop gold passages in the top 10
  (recall@10, measured before the switch to
  [hit rate and MRR](../../wiki/search-metrics.md)).
- It is fast for a single question: about 12 ms on the development laptop.

## Considered

API models would remove the need for PyTorch in dense search. They would
also need an internet connection for every question, and all passages would
have to be embedded again. Prices were checked on 2026-12-15. None of
these models has been scored on this data yet.

| Model | Cost to embed all passages once | Free use |
|---|---|---|
| Gemini `gemini-embedding-2` | About $1.06 | Free tier with rate limits |
| Alibaba Cloud `text-embedding-v4` | About $0.37 | 1 million tokens, about a fifth of the passages |

Gemini is the first one to try, because its free tier may cover the whole
set over several days.
