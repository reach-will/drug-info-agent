# Working on this repo

Read `README.md`, `docs/README.md` (the project wiki) and
`docs/pipeline.md` first. If `notes/plan.md` exists
(private, gitignored), read it too: it holds the plan and the next step.

## Setup and checks

- Python 3.12+, virtual env in `.venv`, installed with `pip install -e ".[dev]"`.
- Run the tests with `python -m pytest -q` (about 1 minute). Tests that need
  the downloaded data or Docker skip when it's missing.

## Commits

- Small [Conventional Commits](https://www.conventionalcommits.org/).
  Subject line at most 50 characters; body wrapped at 72.
- Every commit passes the tests on its own.
- Code, its tests and its `docs/pipeline.md` section go in one commit.
  Generated results and the README table go in a separate one after it.
- Work on a branch per step. Don't merge into `main` or push without the
  maintainer's approval.
- Never commit `data/`, `notes/`, `.env` or other secrets.

## Docs

- Every pipeline step has a section in `docs/pipeline.md`: the command,
  what it reads and writes, how long it takes, and what the tests check.
- The README stays short: what the project is, results, and how to run it.
- README conclusions say only what the numbers support.
- `docs/` is the project wiki (index: `docs/README.md`). Each step updates
  it in the same commits as the code:
  - a page in `docs/concepts/` for each new idea, in plain words, linked
    to the code that uses it;
  - a numbered page in `docs/decisions/` for each decision (status,
    context, decision, why, considered); a changed decision gets a new
    page, and the old one stays;
  - new results in `docs/findings.md`, newest first.
- Use relative markdown links, so pages work on GitHub and in Obsidian.

## Words

- "Drug label" means an FDA drug label document. Never write bare "label",
  which reads like a machine-learning label.
- "Gold passages" are the passages that answer a question (the ground
  truth).

## Stack

- Agent: Google ADK. No LangChain, LangGraph or other agent frameworks.
- Search runs in Python: bm25s, sentence-transformers, numpy. No vector
  database or Elasticsearch.
- Retrieval metrics and significance tests: ranx. Agent evals: ADK's own
  evaluation with custom metrics. No DeepEval or Ragas.
- Check current library docs (especially ADK) before using an API; don't
  rely on memory.
