# 0015: Query recalls and shortages with parameterized SQL tools

**Status:** accepted, 2026-12-23

## Context

Step 2 adds openFDA recalls (`enforcement`) and drug shortages
(`shortages`) from [0001](0001-fdarxbench-and-openfda.md) in Postgres
([0006](0006-postgres-in-docker.md)).

## Decision

Load `shortages`, `enforcement`, and a `drug_labels` lookup table
(`set_id`, `drug_name`) into Postgres via
[`load_openfda.py`](../../scripts/load_openfda.py). Give `lookup_agent`
two parameterized SQL tools in [`db.py`](../../src/drug_info_agent/db.py)
and [`agent.py`](../../src/drug_info_agent/agent.py):
`search_recalls` and `search_shortages`, connected as the read-only
`druginfo_ro` role.

## Why

- Loading only `shortages`, `enforcement`, and `drug_labels` (~20k rows)
  keeps setup fast while covering all Step 2 questions (`ndc` and
  `drugsfda` can be added later if needed).
- Parameterized queries avoid SQL syntax errors on `gemini-3.5-flash-lite`,
  enforce `exact_product` vs `ingredient` labeling, and preserve the
  read-only role guarantee from 0006.

## Considered

**A general `run_sql(query)` tool** would let the model write arbitrary
`SELECT` queries against the schema. It is more flexible for ad-hoc
aggregations, at the cost of schema prompting and SQL generation errors.
We chose fixed parameterized tools first to keep the agent reliable on
recalls and shortages.
