# 0018: Use a structured LookupResult schema between agents

**Status:** accepted, 2026-12-23

## Context

In the two-step agent ([0014](0014-drug-name-filter-and-two-step-agent.md)),
`lookup_agent` passed free-form `lookup_notes` text to `answer_agent`. On
the 30-question baseline (`25 of 30` deterministic pass), four of the five
failures were `answer_agent` misreading coverage or dropping a required
field (`match_type`, `date`, or `not in the drug label`).

## Decision

Define Pydantic models `DrugFact` and `LookupResult` in
[`agent.py`](../../src/drug_info_agent/agent.py), set
`output_schema=LookupResult` and `output_key="lookup_result"` on
`lookup_agent`, and update `answer_agent` to format from `{lookup_result}`.

## Why

- Gives the agent boundary an explicit, testable contract (`lookup_type`,
  `coverage`, `drug_name`, `facts`, `note`).
- Separates coverage detection (`covered`, `not_covered`, `missing_drug`)
  and SQL metadata (`match_type`, `source_id`, `date`) cleanly from final
  prose formatting.
- Reduces free-form paraphrasing drift and makes `not_covered` /
  `missing_drug` rules easier for `answer_agent` to follow.

## Considered

**Keeping free-form `lookup_notes` and tweaking prompts** keeps the code
shorter, but prompt-only fixes on `gemini-3.5-flash-lite` previously
regressed other questions and leave the inter-agent contract untyped.
