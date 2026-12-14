# 0006: Run Postgres in Docker for the openFDA tables

**Status:** accepted, 2026-12-14

## Context

The agent answers questions about products, approvals, recalls and
shortages with SQL. It must not be able to change data, except to save a
pharmacist review request after the user approves.

## Decision

Postgres in Docker (`docker compose`), from the `pgvector/pgvector` image.
The agent connects with a read-only role; only the handoff tool's role can
insert review requests.

## Why

- Roles make "the agent can't write" a rule the database enforces, not
  just the agent's code.
- One command sets it up for anyone who clones the repo.
- Postgres plus Docker adds about 0.5 GB of disk.

## Considered

- **SQLite:** no install, but its read-only mode is per connection, not
  enforced by roles.
- **Postgres installed in WSL or on Windows:** a manual setup that others
  can't reproduce from the repo. On Windows, pgvector also needs a C++
  build.
