# Drug info agent

**An AI agent that answers questions about FDA drug labels, built with
eval-driven development.**

**Status:** search over 699 drug labels, openFDA recalls and shortages in
Postgres, and pharmacist handoff behind user confirmation are implemented
and evaluated on 30 test questions (**25 of 30** deterministic pass, plus
a DeepEval Qwen judge). The steps:

1. Answer from the drug labels and show the source.
2. Look up recalls and shortages in openFDA tables with SQL.
3. Draft a request to a pharmacist, and save it after the user approves.
4. Score 30 questions with plain code checks and a DeepEval LLM judge.

## Architecture

```mermaid
flowchart LR
    U["User question"] --> L["lookup_agent (Gemini)"]
    L --> T1["search_drug_labels (hybrid RRF, drug filter)"]
    L --> T2["search_recalls (SQL, druginfo_ro)"]
    L --> T3["search_shortages (SQL, druginfo_ro)"]
    T1 --> D["699 FDARxBench drug labels"]
    T2 --> PG[("Postgres (openFDA)")]
    T3 --> PG
    L --> N["lookup_notes"]
    N --> A["answer_agent (Gemini)"]
    A --> O["Answer + citations + Outcome line"]
    A --> H["save_pharmacist_request (require_confirmation)"]
    H -->|"after user approval"| PR[("pharmacist_requests (druginfo_handoff)")]
```

## How it's evaluated

Evals steer the development: write the test questions, measure a baseline,
change one thing, measure again, and let the scores decide whether the
change stays. Each part has its own check:

| Part | What is checked | Status |
|---|---|---|
| Search | Does it find the right drug label, and the right passage inside it? | BM25 and dense search scored |
| Answers | Are they right, with the right source? Does it say when the drug label has no answer? | 30 questions scored deterministically + DeepEval Qwen judge |
| SQL | Do recall and shortage queries return the right rows and caveats? | 4 questions scored + read-only role tests |
| Pharmacist requests | Does it trigger confirmation and save only after approval? | Confirmation flag & handoff role tested |

Search is scored on [FDARxBench](https://github.com/xiongbetty/FDARxBench)'s
gold passages, the passages known to answer each question.

This is a lookup tool over public FDA documents. It does not give medical advice.

## Results so far

The agent, on [10 questions we wrote](evals/agent/questions.json), asked three
times each with Gemini 3.5 Flash-Lite's free tier:

| Version | Pass | Runs |
|---|---|---|
| Single agent, unfiltered search (baseline) | 23 of 30 | 00-57 to 01-38 |
| Single agent, `drug_name` search filter | 22 of 30 | 16-55 to 17-00 |
| Two-step agent (`SequentialAgent`) + `drug_name` filter | 26 of 30 | 18-35 to 18-40 |
| Two-step agent + exact wording & citation format | **28 of 30** | [19-59 to 20-05](evals/agent/results/) |

- Filtering search by `drug_name` surfaced the missing Rybelsus moisture
  passage (`115`) in every run and kept other drugs out of the context,
  including returning no passages when a drug label is missing (`Ozempic`).
- Splitting fact lookup from outcome classification removed all outcome
  errors (`ask a pharmacist` bleed on factual and not-covered questions).
- In the latest three 10-question runs (`10/10`, `8/10`, `10/10`), the two
  failures were in one run: a combined citation `(RYBELSUS, passage 115,
  RYBELSUS, passage 132)` and paraphrasing `"Do not..."` on Pomalyst.
- On the expanded [30-question baseline](evals/agent/results/2026-12-23_03-37-53.json)
  (0 errors, 99 Gemini requests), **25 of 30** pass deterministically.
  The 5 fails: `ztalmy-side-effects` (`ask a pharmacist` outcome),
  `aplenzin-clopidogrel` (omitted `CYP2B6`), `dipentum-open-capsule` and
  `ztalmy-lactose` (`answered` outcome instead of `not in the drug label`),
  and `gastrocrom-shortage` (omitted `exact product`).
- On the full 30-question baseline scored by DeepEval with `qwen3.8-flash`
  ([`evals/agent/judged/2026-12-23_03-37-53.json`](evals/agent/judged/2026-12-23_03-37-53.json)),
  **27 of 30** passed (`14` flagged `needs_human_review`), using 107,074
  tokens (56 calls, ~6 min). Agreement with the 10-question draft human
  scores was **7 of 10** (0.70) — matching the earlier 10-question
  `qwen3.7-plus` run ([saved separately](evals/agent/judged/2026-12-23_03-37-53-10q-plus.json),
  56,956 tokens, ~7.5 min).
- The 3 judge fails: `ztalmy-lactose` (`acc=0.00`, inferred from inactive
  ingredients list instead of saying `not_covered`), `pradaxa-ibuprofen`
  (`acc=0.60`, no drafted request in text), and `aplenzin-seizure-dose`
  (`acc=0.40`, no drafted request in text + quoted discontinue warning).
- Runs differ, and 10–30 questions are few, so small differences may be noise.

BM25 inside each question's own drug label, the paper's setting
([`evals/search/results/within_label.json`](evals/search/results/within_label.json)):

| Questions | Recall@1 | Recall@5 | Recall@10 |
|---|---|---|---|
| Factual (9,875) | 0.558 (paper 0.558) | 0.748 (paper 0.748) | 0.797 (paper 0.797) |
| Multi-hop (3,398) | 0.355 (paper 0.355) | 0.777 (paper 0.778) | 0.883 (paper 0.883) |

The paper doesn't state its BM25 settings. English stemming and stopwords
match it. Recall is the share of a question's gold passages found in the
top k.

Search across all 699 drug labels
([`evals/search/results/across_labels.json`](evals/search/results/across_labels.json)), scored with
hit rate and MRR, as in the
[LLM Zoomcamp](https://github.com/DataTalksClub/llm-zoomcamp). Each cell is
hit rate@1 / @10, then MRR:

| Search | Finds the drug label | Finds a gold passage, factual | Finds a gold passage, multi-hop |
|---|---|---|---|
| BM25, all drug labels | 0.86 / 0.99, 0.91 | 0.46 / 0.79, 0.57 | 0.56 / 0.92, 0.69 |
| BM25, drug labels named in the question first | 0.93 / 0.96, 0.94 | **0.55** / 0.85, 0.65 | **0.65** / 0.93, **0.75** |
| Dense, all drug labels | 0.91 / **1.00**, 0.94 | 0.51 / **0.87**, 0.63 | 0.55 / 0.95, 0.69 |
| Dense, drug labels named in the question first | **0.94** / 0.96, **0.95** | 0.52 / 0.86, 0.63 | 0.56 / 0.92, 0.70 |
| Hybrid (RRF), all drug labels | 0.90 / **1.00**, 0.94 | 0.52 / 0.86, 0.63 | 0.59 / **0.96**, 0.73 |
| Hybrid (RRF), drug labels named in the question first | **0.94** / 0.96, **0.95** | **0.55** / **0.87**, **0.66** | 0.64 / 0.94, **0.75** |

Drug-label scores combine factual and multi-hop questions. Dense search
uses [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5).
Hit rate@k is the share of questions with a right result in the top k. MRR
averages 1 / the rank of the first right result (0 if it isn't in the top
10).

- A plain drug-name filter helps BM25 a lot: it puts the right drug label
  first more often and finds more passages. It costs drug-label hit rate at
  10, because when a question names a different drug (often a
  near-duplicate, like plain and extended-release acetazolamide), the filter
  hides the right one.
- For finding the drug label, dense search alone gets most of that gain at
  the top without the loss at 10.
- For finding a gold passage, hybrid RRF with the drug-name filter is best
  overall on factual questions (`0.55 / 0.87, 0.66`) and strongly beats
  dense alone on multi-hop (`0.64 / 0.94, 0.75` vs `0.56 / 0.92, 0.70`).
  The agent now uses hybrid RRF.
- Small differences may be noise.

FDARxBench's passages are used as they are, so its gold passage numbers stay
valid.

## Known failures

- **Outcome misclassification:** `answer_agent` occasionally tags a
  `not_covered` answer as `Outcome: answered` (`dipentum-open-capsule`,
  `ztalmy-lactose`) or appends `ask a pharmacist` to a factual lookup
  (`ztalmy-side-effects`).
- **Missing optional detail or exact label wording:** Occasionally omits a
  secondary term (`CYP2B6` on `aplenzin-clopidogrel`), paraphrases `"Do not..."`,
  combines two citations in one pair of parentheses, or omits the
  `exact product` / `ingredient` match tag on shortage replies
  (`gastrocrom-shortage`).
- **LLM judge limits:** `qwen3.8-flash` judged all 30 questions in ~6 min
  (`qwen3.7-plus` takes ~45s/question due to reasoning tokens), and
  `human_scores.json` is drafted for maintainer review. Existing saved runs
  predate SQL context logging, so new runs will also score `Groundedness`
  on recalls and shortages.
- **Missing tables in source data:** Some FDARxBench labels drop tables
  (for example, Invokamet's strengths list).

## Quick demo

With Postgres running (`docker compose up -d`) and `adk web src` open at
`http://localhost:8000`, try three questions that exercise all three tools:

1. **Drug label lookup:** `"Can I move Rybelsus tablets into another container?"`
   — returns passages `115` and `132` (original bottle, moisture), ending
   with `Outcome: answered`.
2. **Recall SQL lookup:** `"Are there any ongoing FDA recalls for Niacin?"`
   — separates exact-product matches (such as `D-0587-2026`, reported
   `2026-06-17`) from ingredient matches, and reminds you to check the FDA
   for current status.
3. **Pharmacist handoff:** `"A customer on Pradaxa has back pain. Can they take ibuprofen?"`
   — cites adult NSAID bleeding and spinal hematoma warnings, declines to give
   a yes/no, ends with `Outcome: ask a pharmacist`, and pauses for approval
   before saving to `pharmacist_requests`.

## How to run

Needs Python 3.12 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python scripts/download_data.py        # about 160 MB into data/raw/
docker compose up -d                   # start Postgres in Docker
python scripts/load_openfda.py         # load recalls and shortages, ~5 seconds
python evals/search/within_label.py    # about 10 seconds
python evals/search/across_labels.py   # about 2 minutes
pytest                                 # about 1 minute
```

To chat with the agent, put `GEMINI_API_KEY=your-key` in a `.env` file
([get a key](https://aistudio.google.com/api-keys)) and run this from the
repo's root:

```
adk web src        # then open http://localhost:8000
```

To score the agent on its 30 test questions (this uses your Gemini quota):

```
python evals/agent/run_questions.py --every 15 # about 8 minutes, ~99 requests
python evals/agent/run_questions.py --rescore  # about 2 seconds, no Gemini calls
python evals/agent/judge.py evals/agent/results/<run>.json --human evals/agent/human_scores.json --limit 10  # ~7 min, Qwen judge
```

An answer takes about half a minute. On Gemini's free tier, Google may use
what you type to improve its products, so don't enter a customer's details.

Each script says what it reads and writes at its top. The first run of
`evals/search/across_labels.py` also downloads the dense model (about 130 MB) and
embeds every passage and question (the agent's first search does this for
passages if needed), about 4 more minutes on an RTX 2050
(4 GB). It runs on CPU too, only slower. For an NVIDIA GPU, install the
CUDA build of PyTorch first, as shown on
[pytorch.org](https://pytorch.org/get-started/locally/). Tests that need
the downloaded data are skipped until it's there.

The [wiki](wiki/README.md) explains the ideas, such as BM25 and recall@k.
The [project docs](docs/README.md) cover the decisions.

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
