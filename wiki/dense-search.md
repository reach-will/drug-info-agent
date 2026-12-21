# Dense search

**In short:** dense search matches by meaning. A model turns the question
and each [passage](drug-labels-and-gold-passages.md#passage) into lists of numbers (vectors), and the passages whose
vectors are closest to the question's come first.

## Learn it from

1. [The Illustrated Word2vec](https://jalammar.github.io/illustrated-word2vec/)
   Start here for pictures. Read "Personality Embeddings" and "Word
   Embeddings". They show how a list of numbers can hold meaning and how
   two lists are compared. It's about single words; we embed whole passages.
2. [IBM: What is vector embedding?](https://www.ibm.com/think/topics/vector-embedding)
   Read "How to compare vector embeddings" and "Vector embedding for NLP",
   which covers sentences and documents.
3. [Sentence Transformers: Semantic search](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html)
   How to build it with the library we use. Read "Background" and
   "Symmetric vs. Asymmetric Semantic Search". Ours is asymmetric: short
   questions, longer passages.

All opened on 2026-12-16.

## Check yourself

From the
[AI Engineering Field Guide's interview questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/questions.md):

- "What are embeddings?"
- "Where do embeddings fail? Discuss negation, temporal reasoning, and
  precision requirements."
- "Compare sparse vs. dense retrieval. When would you use each?" The sparse
  kind here is [BM25](bm25.md).

## In this project

- **Why we use it:** it can match "renal impairment" to "kidney problems",
  which BM25 can't. A test checks exactly that.
- **How it does:** it [finds the right drug label](recall-at-k.md#two-levels-drug-label-and-passage) more often than plain BM25,
  but BM25 with the [drug-name filter](drug-name-filter.md) often finds
  passages better. See [results](../README.md#results-so-far).
- **Model:** [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5),
  which makes 384 numbers per text and fits a 4 GB GPU. Why a free local
  model: [decision 0007](../docs/decisions/0007-local-embeddings.md).
- **Settings:** questions get the prefix the model was trained with
  ("Represent this sentence for searching relevant passages: "); passages
  don't. Vectors are normalized, so cosine similarity is a plain dot
  product. Passages over 512 tokens (1,843, about 6%) are cut there.
- **Search:** numpy compares the question with
  [all 32,252 passages](within-vs-across-label-search.md). See
  [decision 0003](../docs/decisions/0003-search-in-python.md).
- **Code:** `Encoder`, `top_k()` and `DenseSearch` in
  [`dense.py`](../src/drug_info_agent/dense.py). Vectors are cached in
  `data/cache/embeddings/` and recomputed if the model or texts change.
