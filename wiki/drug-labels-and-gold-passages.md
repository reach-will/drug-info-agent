# Drug labels and gold passages

**In short:** a drug label is the FDA document that comes with a medicine.
Gold passages are the parts of it that answer a test question, so we can
[check whether search found them](search-metrics.md).

## Learn it from

1. [DailyMed: About](https://dailymed.nlm.nih.gov/dailymed/about-dailymed.cfm)
   What drug labels contain, from the US National Library of Medicine. You
   can look up real ones on the same site.
2. [21 CFR 201.57](https://www.law.cornell.edu/cfr/text/21/201.57)
   The rule that sets the sections of a prescription drug label. Use it as a
   reference.
3. [The FDARxBench paper](https://arxiv.org/abs/2603.19539), section 3: how
   the questions and their passages were made.

All opened on 2026-12-16.

## Check yourself

From the
[AI Engineering Field Guide's interview questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/questions.md):

- "How do you build a golden dataset for evaluation? How do you use it for
  regression testing?"

The rest of this page is about our own data.

## Drug label

A drug label is the official FDA document that comes with a medicine (the
package insert). It has standard sections: Indications and Usage, Dosage
and Administration, Contraindications, Warnings, Adverse Reactions and so
on. Each drug label has a `set_id`, the FDA's id for it.

In this project "label" never means a machine-learning label. That's why
the code says `DrugLabel` and `load_drug_labels()`.

[FDARxBench](fdarxbench.md) has 699 drug labels
([the paper](https://arxiv.org/abs/2603.19539) says 700; 5 records in the file
are empty).

## Passage

FDARxBench splits each drug label into passages of about one section each
(32,252 in total, median about 53 words). Search returns passages, and a
passage is identified by its drug label and its number inside it, written
`<set_id>:<number>`.

## Question

A test question tied to one drug label, of one of three types:

| Type | Count | Gold passages |
|---|---|---|
| Factual | 9,875 | Usually 1 (sometimes 2-5) |
| Multi-hop | 3,398 | Always 2: the answer needs both |
| Unanswerable | 3,934 | None: the drug label doesn't answer it |

## Gold passages

The gold passages of a question are the passages that contain its answer.
They are the ground truth that search is scored against, like `y_true` in
classification. Most questions were written by a language model from
passages it was shown, and those passages became the gold ones. See
[how the benchmark was made](fdarxbench.md#how-it-was-made).

This is standard in search benchmarks (TREC, BEIR, MS MARCO): a set of
questions, a collection of documents, and for each question the documents
that answer it. ranx calls these "qrels" (query relevance judgments).

Two quirks of FDARxBench's gold passages:

- **88 wrong numbers.** In 88 multi-hop cases the gold number points to a
  different passage than the text the benchmark quotes; 85 of them are one
  too far. They're kept so scores stay comparable with the paper.
- **Near-duplicates count as wrong.** Some drugs have near-identical drug
  labels (plain and extended-release acetazolamide). A question about one
  may be answered by the other, but only one is gold. This also trips the
  [drug-name filter](drug-name-filter.md).

## Code

- [`src/drug_info_agent/data.py`](../src/drug_info_agent/data.py):
  `load_drug_labels()` and `load_questions()`.
- [`tests/test_data.py`](../tests/test_data.py): the counts and quirks
  above.
