# Pipeline

How to run each step, what it reads and writes, and what checks it.
Steps are listed in the order they run.

## Terms

Short versions; the [wiki](../wiki/README.md) has a page for each idea.

| Term | Meaning |
|---|---|
| Drug label | The official FDA document for one medicine (the package insert), with sections like Indications, Dosage and Warnings. Not a machine-learning label. |
| Passage | One section-sized piece of a drug label, as split by FDARxBench. Search returns passages. |
| Question | A test question from FDARxBench, tied to one drug label. |
| Gold passages | The passages that contain a question's answer. These are the ground truth that search is scored against. |
| qrels / run | ranx's names for the gold passages per question (qrels) and the ranked passages a retriever returned (run). |
| Recall@k | Share of a question's gold passages found in the top k results, averaged over questions. |
| Label-finding | Whether the question's own drug label is among the top k drug labels. Each drug label is ranked by its best passage. With one right answer, recall@k here is just "found or not". |
| Passage-finding | Recall@k on passages, when passages from all drug labels compete. |
| BM25 | Keyword search: ranks passages by the question's words they contain, weighting rare words higher. |
| Dense search | Meaning search: a small model turns each passage and question into a vector (an embedding), and passages are ranked by how close their vector is to the question's. It can match "kidney" to "renal"; BM25 can't. |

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
benchmark quotes for it. 88 multi-hop gold numbers point to the wrong
passage in the benchmark itself (85 of them one too far). They're kept as
they are so scores stay comparable with the paper.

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
- **Writes:** `results/within_label_bm25.json` with our scores next to the
  paper's.
- **Time:** about 10 seconds.
- **Checks** (`tests/test_within_label.py`): BM25 ranks an obviously
  matching passage first, search stays inside each question's drug label,
  recall on a hand-worked example, and a real-data check that fails if the
  scores drift more than 0.005 from the paper.

## 4. Search across all drug labels

```
python scripts/eval_across_labels.py
```

- **What it does:** the realistic setting. A user's question doesn't come
  with its drug label attached, so search has to find the right drug label
  among 699 (32,252 passages) and the right passage in it. Each question is
  scored on label-finding and passage-finding separately, so a miss can be
  traced to the step that failed.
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
- **Checks** (`tests/test_across_labels.py`, `tests/test_dense.py`): passage ids stay unique across
  drug labels, name matching ignores case but needs whole words, the filter
  searches only the named drug labels, a drug label scores as its best
  passage, label-finding and passage-finding are scored separately, the
  11,485 count, and that searching all drug labels scores lower than
  searching one (on 1 in 20 questions, for speed). For dense search: top-k
  ordering, that it plugs into both ways of searching (tested with a tiny
  fake model), and that the real model matches "renal impairment" to a
  passage about "kidney problems" and caches its vectors.

Many "wrong drug" misses are ambiguous questions rather than search errors.
For example, "What are the contraindications for acetazolamide therapy?" is
gold for the *Acetazolamide Extended-Release* drug label, but the plain
*Acetazolamide* drug label answers it too. The benchmark counts only one as
right.

## Run all checks

```
pytest
```

About 1 minute, mostly loading the dense model and compiling ranx. The first run after installing is slower while ranx
compiles. Tests that need the real data are skipped until step 1 has run.
