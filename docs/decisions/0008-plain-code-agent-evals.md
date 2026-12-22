# 0008: Score the agent with plain code checks

**Status:** accepted, 2026-12-15; written down 2026-12-21. Replaces the
evals part of [0005](0005-google-adk.md). The checks are in
[`run_questions.py`](../../evals/agent/run_questions.py).

## Context

0005 chose Google ADK's own evaluation tools. The agent's first 10
questions ([`questions.json`](../../evals/agent/questions.json)) were then
written with facts that code can look for, such as "174 mg".

## Decision

Plain Python checks score the outcome of each question as pass or fail:
the answer and the source it shows. They don't score the steps the agent
took. ADK stays the framework for the agent itself.

Add an LLM judge only where code can't decide, with its own decision page.

## Why

- A wrong strength must fail. A check for each expected fact catches it.
- The same answer always gets the same score, at no cost, and a failure
  names the missing fact.
- Scoring outcomes leaves the agent free to search in a different way and
  still pass.

The limit: code can miss a right answer in other words, and it can't
reliably tell whether the agent added an answer of its own. Reading the
failures, and the passes on questions the drug labels don't cover, will
show whether a judge is needed.

## Considered

ADK's [built-in criteria](https://adk.dev/evaluate/criteria/), read on
2026-12-21:

- **Word overlap with a reference answer (`response_match_score`):** too
  forgiving of a wrong number. For "174 mg, 348 mg and 522 mg", an answer
  with one wrong strength still shares 6 of 7 words. That scores 0.86,
  above the 0.8 threshold in ADK's example.
- **Matching the expected tool calls (`tool_trajectory_avg_score`):**
  scores the steps, not the outcome. By default the calls must match
  exactly, so a differently worded search would fail.
- **LLM-judged criteria:** could handle other wordings, but the judge
  would need checking against answers scored by hand first.

ADK can also run
[our own Python checks](https://adk.dev/evaluate/custom_metrics/) as custom
metrics. That changes how the checks are run, not what they score, so it
stays open until they are built.
