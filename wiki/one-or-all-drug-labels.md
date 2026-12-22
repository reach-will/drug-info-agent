# Searching one drug label or all of them

**In short:** finding the right passage is easier when you already know
which [drug label](drug-labels-and-gold-passages.md#drug-label) to look in. Real questions, like a
[pharmacy technician's](pharmacy-technicians.md), don't tell you, so we test both.

The code calls these within-label and across-label search.

## Learn it from

1. [The FDARxBench paper](https://arxiv.org/abs/2603.19539), section 4.2 and
   Table 3: search inside one known drug label.
2. [Reading Wikipedia to Answer Open-Domain Questions](https://arxiv.org/abs/1704.00051)
   (Chen and others, 2017). The same problem on Wikipedia: first find the
   right article, then the answer in it. The abstract is enough for the
   idea, and it's the only part we've read.

Opened on 2026-12-16.

## Check yourself

Our own questions:

- Which two things can go wrong when searching all drug labels, and how do
  we tell them apart?
- Why is searching all 699 drug labels still easier than real use?

## In this project

| | Within one drug label | Across all drug labels |
|---|---|---|
| Search is given | The question's own drug label, about 46 passages on average | All 699 drug labels, 32,252 passages |
| Tests | Finding the right passage | Finding the right drug label, then the passage |
| Why we run it | To check our data and scoring against the paper | It's closer to real use |

- **How they compare:** scores drop a lot across all drug labels. BM25's passage
  [MRR](search-metrics.md) goes from 0.70 to 0.57 on factual questions and from
  0.82 to 0.69 on multi-hop ones
  ([within](../evals/search/results/within_label.json),
  [across](../evals/search/results/across_labels.json)).
- **Two scores:** each question is scored on both
  [label-finding and passage-finding](search-metrics.md#two-levels-drug-label-and-passage).
- **Still not real use:** the benchmark's questions had to name their drug.
  See [what this means for our scores](fdarxbench.md#what-this-means-for-our-scores).
- **Code:** [`within_label.py`](../src/drug_info_agent/within_label.py) with
  [`evals/search/within_label.py`](../evals/search/within_label.py), and
  [`across_labels.py`](../src/drug_info_agent/across_labels.py) with
  [`evals/search/across_labels.py`](../evals/search/across_labels.py).
