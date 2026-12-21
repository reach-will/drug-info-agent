# Drug-name filter

**In short:** if a question names a drug, search only that drug's
[drug label](drug-labels-and-gold-passages.md#drug-label). If it names none,
[search all of them](within-vs-across-label-search.md).

## Learn it from

- [Pinecone: The missing WHERE clause in vector search](https://www.pinecone.io/learn/vector-search-filtering/)
  Read "Pre-Filtering" and "Post-Filtering". Ours is a pre-filter: it
  narrows the passages before searching. The slowdown the article warns
  about matters less here, because we compare every passage anyway.

Opened on 2026-12-16. The rest of this page is about our own data.

## Check yourself

Our own questions:

- Why can this filter make search worse for some questions?
- Why does it help [BM25](bm25.md) find passages more than it helps
  [dense search](dense-search.md)? (We haven't tested why.)

## In this project

- **Why we use it:** it's cheap, and most of the benchmark's questions name
  their drug. The rules for [making the benchmark](fdarxbench.md) required
  it, so expect less help with real questions.
- **How it does:** it helps BM25 a lot. See
  [findings](../docs/findings.md#a-drug-name-filter-helps-bm25-with-one-failure-mode).
- **How it matches:** case doesn't matter, but whole words do: "Aspirin"
  matches "aspirin" but not "aspirins". If several drugs are named, all
  their drug labels are searched. Of the 13,273 questions with
  [gold passages](drug-labels-and-gold-passages.md#gold-passages), 11,485 name their own drug, 517 name only another drug label's
  drug, and 1,271 name none.
- **Weak spot:** it hides every drug label the question doesn't name. A
  question that says "acetazolamide" never reaches the *Acetazolamide
  Extended-Release* drug label, a
  [near-duplicate](drug-labels-and-gold-passages.md#gold-passages). A softer version could boost named drug
  labels instead of hiding the others. Not tried yet.
- **Code:** `DrugNameMatcher` and `search_named_drugs()` in
  [`across_labels.py`](../src/drug_info_agent/across_labels.py). They work
  with BM25 or dense search.
