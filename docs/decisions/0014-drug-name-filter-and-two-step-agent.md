# 0014: Filter search by drug name and split lookup from outcome

**Status:** accepted, 2026-12-22

## Context

In the first three baseline runs (`23 of 30` pass), the single-turn agent
had two recurring problems:

1. Searching all 699 drug labels at once returned passages from other
   medicines, and for `rybelsus-container` missed passage 115 (which ties
   the original bottle to moisture).
2. Questions starting with "Can I..." or "Can a..." triggered an
   "ask a pharmacist" reflex even when the drug label answered the question
   or didn't cover it. Rewriting the outcome rules in the single prompt
   regressed (`22 of 30` rescored).

## Decision

1. Add an optional `drug_name` filter to
   [`search_drug_labels`](../../src/drug_info_agent/agent.py) and
   [`PassageSearch`](../../src/drug_info_agent/dense.py), returning a note
   when no drug label matches.
2. Split [`root_agent`](../../src/drug_info_agent/agent.py) into a
   two-step `SequentialAgent`: `lookup_agent` searches and extracts
   grounded facts with citations, and `answer_agent` classifies the
   outcome and formats the final response.

## Why

- Adding `drug_name` alone surfaced Rybelsus passage 115 in all three
  runs and reduced wrong-drug noise, though outcome bleed kept the score
  at `22 of 30`.
- Separating fact lookup from outcome classification eliminated outcome
  errors (`26 of 30`, then `28 of 30` after instructing `answer_agent` to
  keep exact wording and one citation per pair of parentheses).

## Considered

**Changing the eval or increasing thinking level** were alternatives.
Testing tool and agent-shape changes first kept the eval intact and
resolved the failures without extra thinking-token latency.
