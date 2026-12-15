# Drug label assistant

**An eval-driven AI agent for FDA drug labels: search, SQL and human
approval, each measured against a baseline before it changes.**

An agent that answers questions about 699 FDA drug labels (the official
documents that come with medicines), built with Google ADK. It combines
drug label search with read-only SQL over openFDA tables (products,
approvals, recalls, shortages). When a question needs a pharmacist, it
drafts a review request and saves it only after the user approves.

**Status:** search is being built and measured now. The SQL tables and the
agent come next.

## How it's evaluated

The project follows eval-driven development: write the test questions,
measure a baseline, change one thing, and measure again. Each part has its
own check:

| Part | What is checked | Status |
|---|---|---|
| Search | Does it find the right drug label, and the right passage inside it? | BM25 and dense search scored; hybrid and a reranker are next |
| SQL | Does the query return the right rows? | Planned |
| Agent | Does it use the right source, say when the drug label has no answer, and hand off when needed? | Planned |
| Safety | Can a question or a document trick it into saving without approval? | Planned |
| Choice of model | How do two models compare on quality, cost and speed? | Planned |

Search is scored on [FDARxBench](https://github.com/xiongbetty/FDARxBench)'s
gold passages, the passages known to answer each question.

This is a lookup tool over public FDA documents. It does not give medical advice.

## Results so far

BM25 inside each question's own drug label, the paper's setting
([`results/within_label_bm25.json`](results/within_label_bm25.json)):

| Questions | Recall@1 | Recall@5 | Recall@10 |
|---|---|---|---|
| Factual (9,875) | 0.558 (paper 0.558) | 0.748 (paper 0.748) | 0.797 (paper 0.797) |
| Multi-hop (3,398) | 0.355 (paper 0.355) | 0.777 (paper 0.778) | 0.883 (paper 0.883) |

The paper doesn't state its BM25 settings. English stemming and stopwords
match it. Recall is the share of a question's gold passages found in the
top k.

Search across all 699 drug labels
([`results/across_labels.json`](results/across_labels.json)),
recall@1 / @10:

| Search | Finds the drug label | Finds the passage, factual | Finds the passage, multi-hop |
|---|---|---|---|
| BM25, all drug labels | 0.86 / 0.99 | 0.43 / 0.71 | 0.28 / 0.68 |
| BM25, drug labels named in the question first | 0.93 / 0.96 | 0.51 / 0.75 | 0.32 / 0.81 |
| Dense, all drug labels | 0.91 / 1.00 | 0.46 / 0.77 | 0.27 / 0.74 |
| Dense, drug labels named in the question first | 0.94 / 0.96 | 0.47 / 0.76 | 0.28 / 0.76 |

Drug-label scores combine factual and multi-hop questions. Dense search
uses [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5).

- A plain drug-name filter helps BM25 a lot: it puts the right drug label
  first more often and finds more passages. It costs recall at 10, because
  when a question names a different drug (often a near-duplicate, like
  plain and extended-release acetazolamide), the filter hides the right one.
- Dense search alone gets most of that gain at the top without the loss at
  10, and the filter adds little to it.
- No significance tests yet; they come with hybrid search.

## Plan

| Part | Approach |
|---|---|
| Search | BM25 (bm25s), dense (small sentence-transformers model), hybrid (RRF), and a cross-encoder reranker over the top 50 |
| Search scoring | Recall@k, MRR and nDCG with [ranx](https://github.com/AmenRa/ranx), split by question type (single-section, multi-hop, unanswerable), with paired significance tests |
| SQL | Postgres in Docker, queried through a read-only role |
| Agent | Google ADK with Gemini |
| Agent evals | ADK evals with custom metrics: correct SQL results, search before answering, handoff when needed, no write without approval. Tool use is scored by outcomes rather than exact tool names, so renaming a tool doesn't break the tests. |

FDARxBench's passages are used as they are, so its gold passage numbers stay
valid.

## How to run

```
pip install -e ".[dev]"
python scripts/download_data.py
python scripts/eval_within_label.py
python scripts/eval_across_labels.py
pytest
```

The [project wiki](docs/README.md) explains the concepts, decisions and
findings. [docs/pipeline.md](docs/pipeline.md) explains each step: what it reads and
writes, how long it takes, what the tests check, and the terms used.

## Data sources

- [FDARxBench](https://github.com/xiongbetty/FDARxBench) (Apache 2.0),
  described in [the paper](https://arxiv.org/abs/2603.19539).
- [openFDA](https://open.fda.gov/) ([CC0 unless noted](https://open.fda.gov/license/)).
  The FDA does not endorse this project.

## Acknowledgements

The choice of skills and tools was informed by the
[AI Engineering Field Guide](https://github.com/alexeygrigorev/ai-engineering-field-guide).

## License

[Apache 2.0](LICENSE), the same as FDARxBench.
