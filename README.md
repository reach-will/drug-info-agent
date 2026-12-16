# Drug info agent

**An AI agent that answers questions about FDA drug labels, built with
eval-driven development.**

**Status:** search over 699 drug labels (the official documents that come
with medicines) works and is scored. The agent is planned, built with
Google ADK:

1. Answer from the drug labels and show the source.
2. Look up recalls and shortages in openFDA tables with SQL.
3. Draft a request to a pharmacist, and save it after the user approves.

## How it's evaluated

Evals steer the development: write the test questions, measure a baseline,
change one thing, measure again, and let the scores decide whether the
change stays. Each part has its own check:

| Part | What is checked | Status |
|---|---|---|
| Search | Does it find the right drug label, and the right passage inside it? | BM25 and dense search scored |
| Answers | Are they right, with the right source? Does it say when the drug label has no answer? | Planned |
| SQL | Does the query return the right rows? | Planned |
| Pharmacist requests | Does it send the right questions, and save only after approval? | Planned |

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
  first more often and finds more passages. It costs drug-label recall at 10, because
  when a question names a different drug (often a near-duplicate, like
  plain and extended-release acetazolamide), the filter hides the right one.
- For finding the drug label, dense search alone gets most of that gain at
  the top without the loss at 10.
- For finding passages, BM25 with the filter scores higher than dense search
  alone on multi-hop questions and at 1 on factual ones. Dense search alone
  is slightly ahead at 10 on factual ones.
- No significance tests have been run yet, so small differences may be
  noise.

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

The [wiki](wiki/README.md) explains the ideas, such as BM25 and recall@k.
The [project docs](docs/README.md) cover the decisions and findings, and
[how each step runs](docs/pipeline.md).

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
