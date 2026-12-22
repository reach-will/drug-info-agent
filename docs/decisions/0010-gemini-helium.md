# 0010: Start the agent on Gemini Helium

**Status:** replaced by [0013](0013-gemini-flash-lite.md), 2026-12-22.
Accepted 2026-12-21.

## Context

[0005](0005-google-adk.md) chose Google ADK with Gemini, but not which
model. Version 1 searches the drug labels, answers with a source, and says
so when they have no answer.

## Decision

Use `gemini-helium` at its default thinking level, `high`. Write that exact
name in the code, not `gemini-flash-latest`, which moves to newer models.

Try a cheaper model after the first scores.

## Why

- Google describes it as for
  [complex everyday tasks](https://ai.google.dev/gemini-api/docs/choosing-a-model),
  which is close to this job.
- It has a free tier.
- A stronger model than the cheapest one makes it easier to tell whether a
  failure comes from the search or from the model.
- An exact name keeps a change of model from looking like a change in our
  scores.

The limits: it was released on 2026-12-18, and we haven't scored it yet. On
the free tier Google uses what is sent to improve its products, so send only
public drug labels and test questions, never a customer's details.

## Considered

Prices are per 1 million tokens, from Google's
[pricing page](https://ai.google.dev/gemini-api/docs/pricing), read on
2026-12-21. None of these models has been scored on our questions yet.

| Model | Input / output | Free tier | What it would change |
|---|---|---|---|
| `gemini-helium` (chosen) | $1.50 / $7.50 | Yes | |
| `gemini-3.5-flash-lite` | $0.30 / $2.50 | Yes | Costs less. Google suggests it for simpler, high-volume tasks. The first cheaper one to try |
| `gemini-4-hydrogen` | $1.50 / $7.50 | Yes | Same price, released 2026-11-12. The fallback if Helium causes problems |
| `gemini-4-neon` | $3.00 / $15.00 | No | Twice the price. Google suggests it for complex coding and analysis |
| `gemini-4-carbon` | $4.00 / $20.00 | No | Over twice the price. Google suggests it for long, difficult work |
