# 0012: End each answer with an outcome line

**Status:** accepted, 2026-12-22

## Context

[0008](0008-plain-code-agent-evals.md) scores the agent with plain code.
When a question has an answer, code can look for its facts. When the right
reply is "not covered" or "ask a pharmacist", there is no fact to look for.

## Decision

The agent ends every answer with one of three lines:

- `Outcome: answered`
- `Outcome: not in the drug label`
- `Outcome: ask a pharmacist`

[`run_questions.py`](../../evals/agent/run_questions.py) compares that line
with the one each question should get.

## Why

- Code can check it exactly, however the rest of the answer is worded.
- It tells a technician at a glance what kind of answer they got.

The limit: the line can be right while the text above it still guesses. The
run file marks those questions `read_by_hand`. If guesses show up there,
that is the evidence for the LLM judge that 0008 leaves open.

## Considered

**Looking for phrases** such as "ask a pharmacist" would leave the agent's
instructions alone. But wording varies. In our first trial, with another
Gemini model, the agent wrote "There is no FDA drug label for Januvia
available in the searched database", which a check for "doesn't cover"
would have failed.
