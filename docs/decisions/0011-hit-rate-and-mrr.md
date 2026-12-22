# 0011: Score search across all drug labels with hit rate and MRR

**Status:** accepted, 2026-12-21

## Context

Search was first scored with recall@k everywhere, the metric in the
FDARxBench paper. [Search metrics](../../wiki/search-metrics.md) explains
all three metrics.

## Decision

- **Across all drug labels:** hit rate@1, @5 and @10, and MRR@10.
- **Inside one drug label:** keep recall@k, to compare with the paper. Hit
  rate and MRR are saved there too, so the two settings can be compared.

[ranx](0004-ranx-for-metrics.md) still calculates all of them.

## Why

- A perfect search can score 1. With recall@1 it can't, because one result
  can't hold several gold passages: the most it could score is 0.83 on
  factual questions and 0.50 on multi-hop ones.
- MRR adds how high the first right passage is, which recall@k ignores.
- They are the metrics of the
  [LLM Zoomcamp](https://github.com/DataTalksClub/llm-zoomcamp/tree/main/04-evaluation),
  the course this project follows.

## Considered

**Keeping recall@k across all drug labels.** It shows something hit rate
hides: whether search found *every* gold passage. Each multi-hop question
has two, and hit rate counts finding one as a success. On those questions
the choice changes which search looks best in the top 10:

| Multi-hop questions, top 10 | Recall@10 | Hit rate@10 |
|---|---|---|
| BM25, drug labels named in the question first | **0.81** | 0.93 |
| Dense, all drug labels | 0.74 | **0.95** |

Dense search finds at least one of the two passages slightly more often,
but BM25 with the filter finds more of them overall. So a high hit rate
doesn't mean the agent has all it needs for a multi-hop answer. If answers
fail because a passage is missing, look at recall@10 again.

The recall scores are from before the switch, on the same questions
(`git show 7cb09d5^:results/across_labels.json`).
