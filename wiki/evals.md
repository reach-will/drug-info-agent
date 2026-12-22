# Evals

**In short:** an eval is a test for a system whose answers can vary. It
gives a score, so you can compare one version with the next.

## Learn it from

1. [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
   Start here. It covers what an eval is made of and three ways to score an
   answer (code, a model, a person) with the strengths and weak spots of
   each.
2. [Hamel Husain: Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
   Use it as a reference. Read "Why is 'error analysis' so important in AI
   evals" and "Why do you recommend binary (pass/fail) evaluations".

Both opened on 2026-12-16; the FAQ was read in part.

**They disagree on one thing.** Anthropic recommends writing evals before
the agent can pass them (eval-driven development). Husain generally advises
against it: failures are hard to predict, so look at real errors first. He
makes an exception where success is clearly defined.

## Check yourself

From the
[AI Engineering Field Guide's interview questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/questions.md):

- "What is "vibes-based" evaluation vs. a formal eval framework? How do you
  build proper evals?"
- "How do you build a golden dataset for evaluation? How do you use it for
  regression testing?"

Our [gold passages](drug-labels-and-gold-passages.md#gold-passages) are one kind of golden dataset.

## In this project

- **Our approach does some of both:** a few questions for what the agent
  must do, then more from the failures it really has.
- **Search** is scored today with [hit rate and MRR](search-metrics.md). The scores are
  in the [README](../README.md#results-so-far), and the code is in
  [`across_labels.py`](../src/drug_info_agent/across_labels.py).
- **The [agent](agents.md)** has its first scores in the
  [README](../README.md#results-so-far). Its 10 questions are in
  [`questions.json`](../evals/agent/questions.json): 6 the [drug labels](drug-labels-and-gold-passages.md#drug-label) answer, 3
  they don't cover, and 1 that asks for
  [medical advice](pharmacy-technicians.md#who-answers-what).
  [`run_questions.py`](../evals/agent/run_questions.py) asks them and scores
  the answers with plain code: see
  [decision 0008](../docs/decisions/0008-plain-code-agent-evals.md) and
  [decision 0012](../docs/decisions/0012-outcome-line.md).
