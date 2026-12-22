# 0009: Keep each eval's code beside its results

**Status:** accepted, 2026-12-21

## Context

Evals were spread over three folders: scripts in `scripts/`, scores in
`results/` and the agent's questions in `evals/`. The agent evals will add
more of each.

## Decision

`evals/` has one folder per thing tested, `search/` and `agent/`. Each
holds its scripts, its questions if we wrote them, and a `results/`
folder. A result file has the same name as the script that writes it.
Code the agent also uses stays in `src/`.

## Why

- The folder shows which script made which scores.
- Alexey Grigorev's
  [evals-workshop](https://github.com/alexeygrigorev/evals-workshop) and
  [Buildcamp code](https://github.com/alexeygrigorev/ai-engineering-buildcamp-code/tree/HEAD/documentation-agent/evals)
  also keep eval code and saved runs together (checked 2026-12-21).

## Considered

- **A top-level `results/`:** easier for a visitor to spot, but the README
  already shows the scores and links to each file.
