# 0005: Build the agent with Google ADK only

**Status:** accepted, 2026-12-13

## Context

The agent needs tools (search, SQL, a pharmacist handoff), a way for the
user to approve actions, a local UI to inspect runs, and evals.

## Decision

Use [Google ADK](https://google.github.io/adk-docs/) with Gemini, and its
own evaluation tools. No LangChain, LangGraph or other agent frameworks.

## Why

- ADK covers tools, approvals, a local dev UI (`adk web`) and evals in one
  framework.
- One framework keeps the project focused on the agent's behaviour, not
  on combining libraries.

## Considered

- **LangChain, LangGraph, LlamaIndex:** overlap with ADK.
- **Phoenix or Langfuse for tracing:** `adk web` is enough for now.
