# 0001: Use FDARxBench and openFDA as the data

**Status:** accepted, 2026-12-13

## Context

The project needs documents with known right answers, to score search,
plus tables, so an agent has questions that need SQL as well as search.

## Decision

- **Documents:** [FDARxBench](https://github.com/xiongbetty/FDARxBench)
  (Apache 2.0): 699 FDA drug labels split into passages, and 17,207
  questions with gold passages. Pinned to one commit.
- **Tables:** [openFDA](https://open.fda.gov/) bulk downloads (CC0):
  products, approvals, recalls and shortages.

## Why

- Gold answers are at passage level, so search can be scored exactly.
- It includes 3,934 unanswerable questions, to test that the agent says
  "the drug label doesn't say" instead of guessing.
- The drug labels join to openFDA's tables by `set_id` (or by ingredient),
  so questions can need both search and SQL.
- A published paper gives baseline scores to reproduce.
- Both licenses allow redistribution.

## Considered

- **SEC filings with T²-RAGBench:** financial documents with tables.
  Gold answers are at page level, and the tables need XBRL cleaning.
- **Mini-Interact:** text-to-SQL databases with short knowledge notes,
  not a document collection to search.
