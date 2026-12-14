# Dense search

## The idea

A small neural model (an embedding model) turns each passage into a list
of numbers, a vector, so that texts with similar meaning get vectors that
point in similar directions. A question is turned into a vector the same
way, and passages are ranked by how close their vector is to the
question's (cosine similarity).

It's called "dense" because every number in the vector is used, unlike
BM25's word counts, where most words are absent from a given passage.

## Settings used here

- Model: [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5),
  33M parameters, 384 numbers per vector. Small enough for a 4 GB GPU.
- Questions get the prefix the model was trained with ("Represent this
  sentence for searching relevant passages: "); passages don't.
- Vectors are normalized, so cosine similarity is a plain dot product.
- Passages longer than 512 tokens (1,843, about 6%) are cut at 512.
- Search compares the question with every passage in numpy: exact, and
  fast enough for 32,252 passages. See
  [decision 0003](../decisions/0003-search-in-python.md).
- Vectors are cached in `data/cache/embeddings/`, keyed by the model and
  the texts, so changing either recomputes them.

## Strengths and limits

- **Good at meaning:** matches "renal impairment" to "kidney problems".
  A test checks exactly that.
- **Weaker on exact terms:** close drug names or dosages can look alike
  to the model. [BM25](bm25.md) covers that.

## Code

- [`dense.py`](../../src/drug_label_assistant/dense.py): `Encoder`
  (embedding and caching), `top_k()` and `DenseSearch`.
- [`tests/test_dense.py`](../../tests/test_dense.py).
