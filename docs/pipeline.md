# Pipeline

How to run each step, what it reads and writes, and what checks it.
Steps are listed in the order they run.

## Terms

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

## Setup

Needs Python 3.12 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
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
`drug_label_assistant.data`, which reads the FDARxBench files into:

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
- **Retrievers:**
  - `bm25_all_labels`: one BM25 index over every passage.
  - `bm25_named_drugs_first`: a baseline. If the question contains a drug
    label's drug name (whole words, any case), search only those drug
    labels. If it names none, search all of them.
- **Splits:** all questions, questions that name their own drug (11,485),
  and questions that don't (1,788). Of those 1,788, 517 name a different
  drug label's drug and 1,271 match no drug name at all.
- **Writes:** `results/across_labels_bm25.json`.
- **Time:** about 50 seconds.
- **Checks** (`tests/test_across_labels.py`): passage ids stay unique across
  drug labels, name matching ignores case but needs whole words, the filter
  searches only the named drug labels, a drug label scores as its best
  passage, label-finding and passage-finding are scored separately, the
  11,485 count, and that searching all drug labels scores lower than
  searching one (on 1 in 20 questions, for speed).

Many "wrong drug" misses are ambiguous questions rather than search errors.
For example, "What are the contraindications for acetazolamide therapy?" is
gold for the *Acetazolamide Extended-Release* drug label, but the plain
*Acetazolamide* drug label answers it too. The benchmark counts only one as
right.

## Run all checks

```
pytest
```

About 20 seconds. The first run after installing is slower while ranx
compiles. Tests that need the real data are skipped until step 1 has run.
