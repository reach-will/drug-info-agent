# Working on this repo

Start by reading `README.md` and `docs/README.md`. If `notes/plan.md` exists (private, gitignored), read
it too: it holds what's next. `docs/` records what was decided and why.
When a planned thing is built, delete it from the plan and document it as
the "Docs" section below says.

## Setup and checks

- Python 3.12+, virtual env in `.venv`, installed with `pip install -e ".[dev]"`.
- Run the tests with `python -m pytest -q` (about 1-2 minutes). Tests that
  need the downloaded data or Docker skip when it's missing.

## Commits

- Write small [Conventional Commits](https://www.conventionalcommits.org/):
  subject line at most 50 characters, body wrapped at 72.
- Make every commit pass the tests on its own, so any commit can be
  checked out, reviewed or reverted safely.
- Put code, its tests and its docs in one commit. Put generated results
  and the README table in a separate commit after it, so code review and
  result review stay apart.
- Work on a branch per step and keep it local: the maintainer reviews
  each branch, then merges and pushes it.

## Parallel sessions

A folder can only be on one branch at a time, so a branch switch changes
the files under every session that shares the folder.

- Let one session at a time edit files or switch branches in the main
  folder. Work in a git worktree in every other session that edits, under
  `.claude/worktrees/`. Sessions that only read can share a folder.
- Before the first edit, run `git status` and `git worktree list`, and ask
  the maintainer if the main folder has changes you didn't make.
- Give each worktree its own `.venv`: the main one is installed from the
  main folder's code. `data/`, `notes/` and `.env` stay in the main folder,
  because git ignores them.

## Limits

These protect things that are hard to undo.

- Keep `data/`, `notes/`, `.env` and any secret out of git. The data is
  downloaded by a script, `notes/` is private, and a pushed secret stays
  in the history of a public repo.
- Merge into `main` and push only when the maintainer says so; the repo
  is public.

## Docs

- Give every pipeline step a line in the README's "How to run" with its
  command and how long it takes, and say what it reads and writes in its
  script's docstring.
- Keep the README short: what the project is, results, and how to run it.
  Its conclusions say only what the numbers support.
- `wiki/` explains ideas and `docs/` records this project. Each has a
  `README.md` as its index. Update them in the same commits as the code:
  - a page in `wiki/` for each new idea, in plain words, laid out as
    `wiki/README.md` says: linked to the code that uses it, and each
    term linked to its page where it first appears;
  - a numbered page in `docs/decisions/` for each decision (status,
    context, decision, why, considered). Under "considered", list an
    alternative only with a real comparison: what it would change and the
    evidence. Otherwise leave other tools unmentioned, so options stay
    open. When a decision changes, add a new page and keep the old one as
    a record;
  - new results in the README's "Results so far".
- Keep the wiki useful with four habits:
  - follow `wiki/wiki-walks.md` when adding, changing, splitting or linking
    wiki pages;
  - when the maintainer asks how something works and the answer is worth
    keeping, offer to save it as a wiki page;
  - link each outside claim to its source, date anything that can change,
    and list the sources the project relies on in `wiki/sources.md`;
  - at the end of each version, check `wiki/` and `docs/` for outdated or
    contradictory pages.
- Use relative markdown links, so pages work on GitHub and in Obsidian.
  A test checks that every link resolves and every page is indexed.

## Words

- Write "drug label" for an FDA drug label document. Bare "label" reads
  like a machine-learning label, which confused readers before.
- Write "gold passages" for the passages that answer a question (the
  ground truth).

## Stack

Each choice has a page in `docs/decisions/` with the reasons and the
alternatives considered.

- Agent: Google ADK, for all agent code, so the project shows one
  framework in depth.
- Search: Python with bm25s, sentence-transformers and numpy. At 32k
  passages exact search in numpy is fast, and the agent and the
  experiments share the same code.
- Search metrics, significance tests and rank fusion: ranx.
- Agent evals: plain code checks that score outcomes. Add an LLM judge
  where code can't decide, with a decision page when it's added.
- Add a tool when a test result shows the need or the maintainer asks for
  it, so the project stays small.
- Look up current library docs (especially ADK's) before using an API.
  These libraries change quickly, and remembered APIs are often out of
  date.
