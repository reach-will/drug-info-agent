# Pipeline

How to run each step, what it reads and writes, and what checks it.
Steps are listed in the order they run.

New to the terms? The [wiki](../wiki/README.md) explains them. Start with
[drug labels and gold passages](../wiki/drug-labels-and-gold-passages.md)
and [recall@k, hit rate and MRR](../wiki/recall-at-k.md).

## Setup

Needs Python 3.12 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

Dense search runs on CPU, but a GPU is much faster. For an NVIDIA GPU,
install the CUDA build of PyTorch first, as shown on
[pytorch.org](https://pytorch.org/get-started/locally/), for example:

```
pip install torch --index-url https://download.pytorch.org/whl/cu126
```

## 1. Download the data

```
python scripts/download_data.py
```

- **Reads:** FDARxBench from GitHub (pinned to one commit) and openFDA's
  bulk downloads.
- **Writes:** `data/raw/`, about 160 MB, plus `data/raw/manifest.json` with
  each file's source, date, record count and SHA-256.
- **Reruns:** skips files that are already complete. `--refresh` gets the
  latest openFDA data, which changes over time.
- **Checks:** `tests/test_download_data.py`.

| File in `data/raw/` | Contents |
|---|---|
| `fdarxbench/labels.jsonl` | Drug labels split into passages |
| `fdarxbench/qa.jsonl` | Questions with gold answers and gold passages |
| `openfda/shortages.json.zip` | Drug shortages |
| `openfda/enforcement.json.zip` | Drug recalls |
| `openfda/ndc.json.zip` | Drug products |
| `openfda/drugsfda.json.zip` | Drug approvals |
| `openfda/linked_labels.jsonl.gz` | Full drug labels for drugs with a shortage or recall (not used yet) |
| `manifest.json` | Source, date, record count and SHA-256 of every file |

FDARxBench is pinned to one commit, so it never changes. openFDA publishes
only its current data, so a later download can differ; `manifest.json`
records which version you have.

The data isn't stored in this repo. Both sources allow redistribution
(FDARxBench is Apache 2.0, openFDA is CC0), so a fixed snapshot could be
published later.

## 2. Load drug labels and questions

There's no command for this step: every later step calls
`drug_info_agent.data`, which reads the FDARxBench files into:

- **Drug labels:** 699 labels, each a list of passages. The file has 704
  records; 5 have no id or passages and are skipped. The paper says 700.
- **Questions:** 17,207 questions: 9,875 factual and 3,398 multi-hop, each
  with gold passage numbers, and 3,934 unanswerable ones with no gold
  passages.

**Checks** (`tests/test_data.py`): the counts above, that every question's
drug label exists, and that each gold passage number points to the text the
benchmark quotes for it, apart from
[88 known errors](findings.md#the-benchmark-has-88-wrong-gold-passage-numbers)
in the benchmark.

## 3. Reproduce the paper's BM25 baseline

```
python scripts/eval_within_label.py
```

- **What it does:** for each factual and multi-hop question, ranks only the
  passages of that question's own drug label with BM25, then scores
  recall@1, @5 and @10 per question type. This is the setting of the
  FDARxBench paper (Table 3). It is easier than searching all drug labels,
  which comes next.
- **Settings:** bm25s with English stemming and stopwords. The paper
  doesn't state its settings; these are the ones that match it.
- **Writes:** `results/within_label_bm25.json` with our recall next to the
  paper's, plus hit rate and MRR to compare with step 4.
- **Time:** about 10 seconds.
- **Checks** (`tests/test_within_label.py`): BM25 ranks an obviously
  matching passage first, search stays inside each question's drug label,
  recall on a hand-worked example, and a real-data check that fails if the
  scores drift more than 0.005 from the paper.

## 4. Search across all drug labels

```
python scripts/eval_across_labels.py
```

- **What it does:** searches all 699 drug labels (32,252 passages) at once.
  This is [more realistic](../wiki/within-vs-across-label-search.md) than
  step 3, but real questions
  [may be harder](../wiki/fdarxbench.md#what-this-means-for-our-scores).
  Each question is scored on finding the drug label and on finding
  a gold passage, so a miss can be traced to the step that failed. Scores
  are hit rate@1, @5, @10 and MRR@10, as in the LLM Zoomcamp.
- **Retrievers:** BM25 and dense search, each run two ways:
  - `*_all_labels`: rank every passage.
  - `*_named_drugs_first`: a baseline filter. If the question contains a
    drug label's drug name (whole words, any case), search only those drug
    labels. If it names none, search all of them.
- **Dense model:** [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5)
  (33M parameters, 384-number vectors), with the query prefix the model
  expects. Passages longer than 512 tokens (about 6%) are cut at 512.
- **Splits:** all questions, questions that name their own drug (11,485),
  and questions that don't (1,788). Of those 1,788, 517 name a different
  drug label's drug and 1,271 match no drug name at all.
- **Writes:** `results/across_labels.json`, and the embeddings to
  `data/cache/embeddings/` so later runs skip the model.
- **Time:** about 2 minutes, plus about 4 minutes the first time to embed
  32,252 passages and 13,273 questions on an RTX 2050 (4 GB). The first run
  also downloads the model (about 130 MB).
- **Checks:**
  - `tests/test_across_labels.py`: the drug-name filter matches whole words
    and searches only the named drug labels, the two scores are kept
    separate, hit rate and MRR on a hand-worked example, and searching all
    drug labels scores lower than searching one (on 1 in 20 questions, for
    speed).
  - `tests/test_dense.py`: results are ranked correctly, vectors are cached,
    and the real model matches "renal impairment" to "kidney problems".

Some misses are ambiguous questions rather than search errors. See
[findings](findings.md#a-drug-name-filter-helps-bm25-with-one-failure-mode).

## Run all checks

```
pytest
```

About 1 minute, mostly loading the dense model. The first run after
installing is slower while ranx compiles. Tests that need the real data are
skipped until step 1 has run.
