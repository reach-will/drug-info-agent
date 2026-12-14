# Recall@k

## The idea

Search returns a ranked list. Recall@k asks: of the passages that answer
the question (its [gold passages](drug-labels-and-gold-passages.md)), what
share made it into the top k?

For one question: `recall@k = (gold passages in the top k) / (all gold passages)`.
The score for a set of questions is the average.

## Worked example

Two multi-hop questions, each with 2 gold passages:

| Question | Gold | Top result | Recall@1 |
|---|---|---|---|
| q1 | 0, 1 | 0 | 1 of 2 = 0.5 |
| q2 | 2, 3 | 9 | 0 of 2 = 0 |

Recall@1 = (0.5 + 0) / 2 = 0.25. This exact case is a test in
[`tests/test_within_label.py`](../../tests/test_within_label.py).

Note that a multi-hop question can never reach recall@1 = 1: one result
can't hold both gold passages.

## Why k matters

- **k = 1** asks "is the very first result right?" It matters when an
  answer is built from the top result alone.
- **k = 10** asks "is it somewhere a reader or an LLM would look?" An
  agent usually reads several results, so this is closer to how search
  gets used.

## Two levels: drug label and passage

Across all drug labels, each question is scored twice:

- **Label-finding:** is the question's own drug label in the top k drug
  labels? Each drug label is ranked by its best passage. There's one right
  drug label, so this is simply "found or not".
- **Passage-finding:** recall@k on passages, with passages from every drug
  label competing.

Scoring both shows which step fails: finding the wrong drug label, or the
wrong passage inside the right one.

## Code

- [`within_label.py`](../../src/drug_label_assistant/within_label.py):
  `score_by_task()` builds ranx's qrels and run and scores each question
  type.
- [`across_labels.py`](../../src/drug_label_assistant/across_labels.py):
  `score_both()` and `to_label_run()` for the two levels.
