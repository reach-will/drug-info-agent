# Evals

An eval is a test for a system whose answers can vary. A normal test asks
"is the output exactly this?". An eval asks "is the output good enough?",
and gives a score to compare versions with.

## Three ways to score an answer

| Way | Good for | Weak spot |
|---|---|---|
| Plain code | Facts you can check: the right source, the right number, a request saved or not | Needs a clear rule |
| LLM as a judge | Meaning: does the passage support the answer? | Makes mistakes, so compare it with human scores |
| A person | Deciding what "good" means | Slow |

Start with code, add a judge where code can't decide, and score some
answers by hand to see whether the judge can be trusted. Pass or fail is
easier to agree on than a score from 1 to 5.

## Evals that steer development

1. Write the test questions.
2. Measure a baseline.
3. Read the failures and find their cause.
4. Change one thing and measure again.
5. Keep the change if the score improves.

This is called eval-driven development, and people disagree about it.
[Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
recommends it. [Hamel Husain](https://hamel.dev/blog/posts/evals-faq/)
answers "Generally no": failures are hard to predict, so look at real
errors first and write evals for those. This project does some of both: a
few questions for what the agent must do, then more from the failures it
really has.

## In this project

Search is scored today, with [recall@k](recall-at-k.md). The code is in
[`across_labels.py`](../src/drug_info_agent/across_labels.py) and the
scores are in [findings](../docs/findings.md). The agent's first 10
questions are in [`questions.json`](../evals/questions.json), written before
the agent: 6 the drug labels answer, 3 they don't cover, and 1 that asks for
medical advice.

Sources: the two pages above, read 2026-12-15. See [sources](sources.md).
