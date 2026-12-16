# Within-label vs across-label search

## Within one drug label (the paper's setting)

The [FDARxBench paper](https://arxiv.org/abs/2603.19539) gives search only the
passages of the question's own drug label, about 46 on average, and asks it to find the right one. This
tests whether search can find the right section, assuming the drug label
is already known.

This project reproduces that setting exactly, as a check that the data
and scoring are right. See [findings](../docs/findings.md).

## Across all drug labels (the realistic setting)

A real question doesn't come with its drug label attached. Search has to
pick the right passage out of all 32,252, from 699 drug labels. That adds
a step that can fail: finding the right drug label. So each question is
scored on both [label-finding and passage-finding](recall-at-k.md#two-levels-drug-label-and-passage).

The gap between the two settings is large: BM25's passage recall@10 drops
from 0.88 to 0.68 on multi-hop questions.

## Code

- [`within_label.py`](../src/drug_info_agent/within_label.py) and
  [`scripts/eval_within_label.py`](../scripts/eval_within_label.py).
- [`across_labels.py`](../src/drug_info_agent/across_labels.py) and
  [`scripts/eval_across_labels.py`](../scripts/eval_across_labels.py).
