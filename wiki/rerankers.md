# Rerankers

A reranker is a second, more careful look at search results. Search picks
about 50 likely passages from all of them. The reranker scores each one
against the question and puts the best first.

## Why it can be more accurate

- [Dense search](dense-search.md) turns the question and the passage into
  vectors separately, then compares the vectors. That is fast, but fine
  details get lost. This kind of model is a **bi-encoder**.
- A reranker reads the question and the passage together, so each word can
  be compared with every other word. It gives one relevance score. This
  kind of model is a **cross-encoder**.

Reading every passage this way would be too slow, so it runs only on the
best few. It can reorder what search found, but can't add a passage that
search missed.

## An example from this data

Question: "What is the median plasma half-life of POMALYST in patients with
multiple myeloma (MM) or Kaposi's sarcoma (KS)?"

- Dense search put a passage about a clinical trial in KS patients first:
  the right drug, but not the answer.
- After reranking, the passage with the half-life moved from 15th to 1st.

Other questions got worse. In an informal trial on 200 questions, the right
passage moved up for 55 and down for 34. The example shows how it works;
only a full, saved comparison can show whether it helps.

## In this project

Not used yet. The trial used
[ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2),
a small model that runs locally.

Further reading: [retrieve and
re-rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
in the Sentence Transformers docs.
