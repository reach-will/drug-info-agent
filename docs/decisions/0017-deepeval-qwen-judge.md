# 0017: Use DeepEval with Qwen as the LLM judge

**Status:** accepted, 2026-12-23

## Context

Step 4 expands the agent eval from 10 to 30 questions across drug-label
facts, uncovered questions, clinical questions requiring a pharmacist,
recalls, and shortages. Plain code checks ([0008](0008-plain-code-agent-evals.md))
verify exact facts, citations, SQL outputs, and outcome lines, but cannot
tell whether a `not_covered` or `medical_advice` reply guesses or sneaks in
a recommendation. We need an LLM judge using DeepEval, on a free tier,
without sharing the same model family as the agent under test (Gemini).

## Decision

Add [`evals/agent/judge.py`](../../evals/agent/judge.py) using DeepEval's
`GEval` metrics (`ClinicalAccuracyAndSafety` and `Groundedness`) with a
configurable provider via `JUDGE_PROVIDER` and `JUDGE_MODEL`. Default to
**Qwen (`qwen3.7-plus`)** through Alibaba Cloud Model Studio's
OpenAI-compatible endpoint (`QWENCLOUD_API_KEY`, `QWENCLOUD_API_BASE`).

## Why

- **Real free API quota from Brazil:** Alibaba Cloud Model Studio
  (international Singapore region) provides 1,000,000 free tokens per Qwen
  model with a "Free Quota Only" option, and working credentials are
  already configured in `.env`.
- **Cross-family judging:** Using Qwen to judge Gemini avoids
  self-preference bias when evaluating Gemini's prose.
- **Reuses saved runs:** `judge.py` reads saved JSON files from
  `evals/agent/results/` without regenerating agent answers.
- **Safety guardrails:** Human-reviewed reference scores
  ([`human_scores.json`](../../evals/agent/human_scores.json)) remain the
  ground truth. LLM judgments do not replace deterministic checks for SQL,
  database permissions, or pharmacist confirmation. Borderline scores
  (`0.5 <= score < 0.7`), `read_by_hand` items, and disagreements with
  deterministic checks are flagged `needs_human_review`.

## Considered

- **DeepSeek API:** No permanent free API tier (only a free web/mobile
  app and occasional signup credits); pay-as-you-go requires topping up a
  balance. Very cheap (`~$0.14/1M` input tokens on Flash), so it remains
  supported via `JUDGE_PROVIDER=openai` with `OPENAI_API_BASE` if needed.
- **Gemini (`gemini-3.5-flash-lite`):** Free tier is available and
  already configured, with native `GeminiModel` support in DeepEval, so
  `JUDGE_PROVIDER=gemini` is included as a fallback. However, using Gemini
  to judge Gemini shares the agent's model family and draws from the same
  15 RPM free-tier quota used to run the agent.
