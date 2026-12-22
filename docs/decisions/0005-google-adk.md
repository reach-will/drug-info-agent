# 0005: Build the agent with Google ADK only

**Status:** accepted, 2026-12-13. The evals part is replaced by
[0008](0008-plain-code-agent-evals.md).

## Context

The agent needs tools (search, SQL, a pharmacist handoff), a way for the
user to approve actions, a local UI to inspect runs, and evals.

## Decision

Use [Google ADK](https://google.github.io/adk-docs/) with Gemini, and its
own evaluation tools, for all agent code.

## Why

- The project is meant to show ADK in depth; this was a fixed choice
  from the start, not the result of comparing frameworks.
- ADK covers tools, approvals, a local dev UI (`adk web`) and evals in one
  framework.
- One framework keeps the project focused on the agent's behaviour, not
  on combining libraries.

## Considered

Other agent frameworks weren't compared. Tracing uses `adk web` for now;
a dedicated tracing tool can be evaluated later if runs get hard to
inspect.
