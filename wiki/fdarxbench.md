# FDARxBench

**In short:** the benchmark behind this project's [search scores](recall-at-k.md). It has
FDA [drug labels split into passages](drug-labels-and-gold-passages.md), and questions whose answers are known. It
comes from Stanford, the University of Washington and the FDA.

## Learn it from

1. [The paper](https://arxiv.org/abs/2603.19539). Read section 3 for how it
   was made, Table 3 for the search scores, and Appendix B for the details.
2. [The data on GitHub](https://github.com/xiongbetty/FDARxBench).

Unless a line says otherwise, the facts below come from the paper (version
2, read in part on 2026-12-15).

## Check yourself

From the Field Guide's
[project deep dive questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/03-project-deep-dive.md):

- "How did you handle data quality and preprocessing challenges?"

## What it was made for

Testing language models on the work of FDA staff who assess generic drugs.
This project borrows it for
[pharmacy technicians](pharmacy-technicians.md), who may ask different
things in different words.

## How it was made

1. **Drug labels:** 700 picked at random from human prescription drugs.
   Topical, irrigational, intradermal and inhaled drugs were left out.
2. **Questions:** some factual questions fill in templates, such as "What
   is {drug} used to treat?". GPT-4o-mini wrote the other factual ones and
   the multi-hop ones from passages it was shown.
3. **Unanswerable questions:** templates filled with a term that a
   [keyword search](bm25.md) doesn't find in the drug label, then reworded by a model.
4. **Filtering:** fixed rules, then a model as the judge. Three FDA
   reviewers rated 50 questions to guide and check that judge. They did
   not review every question.

## What this means for our scores

- **Finding the drug label may be easier than in real use.** The rules
  required each question to mention its drug by name or a known alias.
  Real questions can be vague or misspelled. This also suits the
  [drug-name filter](drug-name-filter.md).
- **Questions may share words with their passage,** because most were
  written from it. That can favour keyword search such as
  [BM25](bm25.md).
- **Not every drug label is tested.** By our count, 450 of the 699 have an
  answerable question. The others still compete in
  [search across all drug labels](within-vs-across-label-search.md).
- **Some gold passages are debatable.** See the
  [two quirks](drug-labels-and-gold-passages.md#gold-passages) we found.

The scores are good for comparing search methods on the same questions.
They don't show how search would do on technicians' own questions.

## Code

- [`download_data.py`](../scripts/download_data.py) gets the data, pinned
  to one commit.
- [`data.py`](../src/drug_info_agent/data.py) loads it.

Why it was chosen: [decision 0001](../docs/decisions/0001-fdarxbench-and-openfda.md).
