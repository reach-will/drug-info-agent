# Findings

What the results have shown so far, newest first. Numbers come from the
files in [`results/`](../results/). Small differences may be noise.

Search across all drug labels is scored with hit rate and MRR since
2026-12-21. The older sections below used recall@k, and their numbers are
kept as they were.

## With hit rate, dense search is best at 10; BM25 with the filter at 1

We switched to hit rate and MRR, the metrics the
[LLM Zoomcamp](https://github.com/DataTalksClub/llm-zoomcamp) uses (see
[recall@k, hit rate and MRR](../wiki/recall-at-k.md)). Hit rate only needs
one gold passage in the top k, while recall needs all of them. That changes
one conclusion: on multi-hop questions, BM25 with the filter no longer wins
at every k.

| Finds a gold passage | BM25 with the filter | Dense alone |
|---|---|---|
| Factual, hit rate@1 | **0.55** | 0.51 |
| Factual, hit rate@10 | 0.85 | **0.87** |
| Factual, MRR | **0.65** | 0.63 |
| Multi-hop, hit rate@1 | **0.65** | 0.55 |
| Multi-hop, hit rate@10 | 0.93 | **0.95** |
| Multi-hop, MRR | **0.75** | 0.69 |

Searching all drug labels is still harder than searching one: BM25's
passage MRR drops from 0.70 to 0.57 on factual questions and from 0.82 to
0.69 on multi-hop ones. Drug-label scores don't change, because each
question has one right drug label, so hit rate equals recall there.

Sources: [`results/across_labels.json`](../results/across_labels.json),
[`results/within_label_bm25.json`](../results/within_label_bm25.json).

## Dense search mostly beats plain BM25, but not BM25 with the filter

Across all 699 drug labels, dense search puts the question's drug label
first for 91% of questions, against 86% for [BM25](../wiki/bm25.md). It
also finds more gold passages by 10 results (factual 0.77 vs 0.71,
multi-hop 0.74 vs 0.68).

For finding the drug label, dense search alone gets most of the gain that
the [drug-name filter](../wiki/drug-name-filter.md) gives BM25 at the top,
without its loss at 10.

For finding passages, BM25 with the filter often does better:

| Passage recall | BM25 with the filter | Dense alone |
|---|---|---|
| Factual @1 | **0.51** | 0.46 |
| Factual @5 | 0.70 | 0.70 |
| Factual @10 | 0.75 | **0.77** |
| Multi-hop @1 | **0.32** | 0.27 |
| Multi-hop @5 | **0.70** | 0.62 |
| Multi-hop @10 | **0.81** | 0.74 |

Keyword matching and meaning matching win in different places,
which is the case for combining them (hybrid search, planned).

Source: [`results/across_labels.json`](../results/across_labels.json).

## A drug-name filter helps BM25, with one failure mode

Searching only the drug labels a question names raises BM25's
label-finding at 1 from 0.86 to 0.93, and passage-finding too. It lowers
label-finding at 10 from 0.99 to 0.96: 517 questions name a different
drug label's drug, often a near-duplicate, and the filter hides the right
one.

Many of those misses are ambiguous questions, not search errors. "What
are the contraindications for acetazolamide therapy?" is gold for the
*Acetazolamide Extended-Release* drug label, but the plain *Acetazolamide*
drug label answers it too.

Source: [`results/across_labels.json`](../results/across_labels.json).

## Searching all drug labels is much harder than searching one

The FDARxBench paper searches only inside each question's own drug label.
Searching all 699 at once, BM25's passage recall@10 drops from 0.80 to
0.71 on factual questions and from 0.88 to 0.68 on multi-hop ones. See
[within-label vs across-label search](../wiki/within-vs-across-label-search.md).

## The paper's BM25 scores reproduce exactly

BM25 inside each question's own drug label matches the paper's Table 3 to
three decimals (one multi-hop number differs by 0.001). The paper doesn't
state its BM25 settings; English stemming plus stopword removal is what
matches.

Source: [`results/within_label_bm25.json`](../results/within_label_bm25.json).

## The benchmark has 88 wrong gold passage numbers

In 88 multi-hop cases, the gold passage number points to a different
passage than the text the benchmark quotes; 85 of them are one too far.
They're kept as they are so scores stay comparable with the paper. See
[drug labels and gold passages](../wiki/drug-labels-and-gold-passages.md).
