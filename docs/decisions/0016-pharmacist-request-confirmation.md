# 0016: Save pharmacist requests only after ADK confirmation

**Status:** accepted, 2026-12-23

## Context

Step 3 drafts a pharmacist review request when a question needs clinical
judgment, and must save it to Postgres only after the user approves
([0006](0006-postgres-in-docker.md)).

## Decision

1. Add a `pharmacist_requests` table and a `druginfo_handoff` Postgres
   role that can only `SELECT` and `INSERT` on `pharmacist_requests`.
2. Wrap `save_pharmacist_request` in ADK's
   `FunctionTool(save_pharmacist_request, require_confirmation=True)` on
   `answer_agent`.

## Why

- `require_confirmation=True` makes ADK pause and ask the user to
  approve the drafted arguments before executing `save_pharmacist_request`.
- Separating `druginfo_handoff` from `druginfo_ro` enforces in Postgres
  that read tools cannot write and the handoff tool cannot modify other
  tables.

## Considered

**A two-turn prompt instruction** ("draft in text, then save if the user
says yes") relies only on the model following instructions and does not
block an early tool call in code.
