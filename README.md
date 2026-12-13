# Drug label assistant

Agentic RAG over 700 FDA drug labels, built with Google ADK. The project has
two parts:

1. **A retrieval study.** It compares BM25, dense, hybrid and reranked
   search on [FDARxBench](https://github.com/xiongbetty/FDARxBench)'s gold
   passages. Each method is scored on two steps: finding the right label
   among all 700, and finding the right passage inside it.
2. **An agent.** It answers questions by combining label search with
   read-only SQL over openFDA tables (products, approvals, recalls,
   shortages). When a question needs a pharmacist, it drafts a review
   request and saves it only after the user approves.

**Status:** the data download works. Search, SQL and the agent come next.

This is a lookup tool over public FDA documents. It does not give medical advice.

## Plan

| Part | Approach |
|---|---|
| Search | BM25 (bm25s), dense (small sentence-transformers model), hybrid (RRF), and a cross-encoder reranker over the top 50 |
| Search scoring | Recall@k, MRR and nDCG with [ranx](https://github.com/AmenRa/ranx), split by question type (single-section, multi-hop, unanswerable), with paired significance tests |
| SQL | Postgres in Docker, queried through a read-only role |
| Agent | Google ADK with Gemini |
| Agent evals | ADK evals with custom metrics: correct SQL results, search before answering, handoff when needed, no write without approval. Tool use is scored by outcomes rather than exact tool names, so renaming a tool doesn't break the tests. |

FDARxBench's passages are used as they are, so its gold passage IDs stay valid.

## Get the data

Needs Python 3.12 or newer, with no other packages.

```
python scripts/download_data.py
```

Files go to `data/raw/`. Running it again skips files that are already complete.
Use `--refresh` to get the latest openFDA data.

| File | Contents |
|---|---|
| `fdarxbench/labels.jsonl` | Drug labels split into passages |
| `fdarxbench/qa.jsonl` | Questions with gold answers and gold passages |
| `openfda/shortages.json.zip` | Drug shortages |
| `openfda/enforcement.json.zip` | Drug recalls |
| `openfda/ndc.json.zip` | Drug products |
| `openfda/drugsfda.json.zip` | Drug approvals |
| `openfda/linked_labels.jsonl.gz` | Full labels of drugs that have a shortage or recall (not used yet) |
| `manifest.json` | Source, date, record count and SHA-256 of every file |

FDARxBench is pinned to one commit, so it is always the same. openFDA publishes
only its current data, so a later download can differ. `manifest.json` records
which version you have.

## Data sources

- [FDARxBench](https://github.com/xiongbetty/FDARxBench) (Apache 2.0),
  described in [the paper](https://arxiv.org/abs/2603.19539).
- [openFDA](https://open.fda.gov/) ([CC0 unless noted](https://open.fda.gov/license/)).
  The FDA does not endorse this project.
