# 0013: Run the agent on Gemini 3.5 Flash-Lite

**Status:** accepted, 2026-12-22. Replaces [0010](0010-gemini-helium.md).

## Context

0010 chose Gemini Helium partly for its free tier. That tier turned out to
allow 20 requests a day. A question takes at least two, one to search and
one to answer, so a full run of the 10 test questions uses a whole day.
The project should be free to develop.

## Decision

Use `gemini-3.5-flash-lite` at its default thinking level, `minimal`, on the
free tier. Write the exact name in the code, as before.

Move to a stronger model if the scores show that the model, not the search,
causes the failures.

## Why

- Among the text models, AI Studio shows the best free limits for 3.5 and
  3.1 Flash-Lite. 3.1 may be shut down from 2027-05-07, and
  [Google names 3.5 as its replacement](https://ai.google.dev/gemini-api/docs/deprecations).
- It passed the three test questions we tried, one of each type, in about 3
  seconds each. Three questions are a first look, not proof.

The free tier allows 15 requests a minute (from an error message,
2026-12-22), so `run_questions.py` spaces the questions out.

The limit from 0010 still holds: on the free tier Google uses what is sent
to improve its products, so never send a customer's details.

## Considered

Tried on 2026-12-22 with the same instructions, search and scoring:

| Model | Result | What it would change |
|---|---|---|
| `gemini-helium` | Passed the 1 question asked | 20 free requests a day, or paying |
| `gemini-4-live` | Passed the same 3, in 10 to 36 seconds | [No daily limit is set](https://ai.google.dev/gemini-api/docs/rate-limits#gemini-4-live) on the free tier. It replies in speech, so scoring would depend on a transcript, and it needs a live connection |
