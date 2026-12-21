# Rerankers

**In short:** a reranker takes a second, slower look at the best results
of a first search, such as [BM25](bm25.md) or [dense search](dense-search.md),
and puts them in a better order. It can't add a
[passage](drug-labels-and-gold-passages.md#passage) that search missed.

## Learn it from

1. [Pinecone: Rerankers and two-stage retrieval](https://www.pinecone.io/learn/series/rag/rerankers/)
   Start here. Read "Power of Rerankers", which has diagrams of the two
   kinds of model and why one is slower but more accurate.
2. [Sentence Transformers: Retrieve & Re-Rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
   How to build it with the library we use, with a diagram of the whole
   pipeline.

Both opened on 2026-12-16.

## Check yourself

From the
[AI Engineering Field Guide's interview questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/questions.md):

- "What is re-ranking and why is it needed on top of vector retrieval?
  Explain cross-encoder vs. bi-encoder."

## In this project

Not used yet. We ran one informal trial on 200 questions, with
[ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2),
a small model that runs locally. The right [passage](drug-labels-and-gold-passages.md#gold-passages) moved up for 55
questions and down for 34. Only a full, saved comparison can show whether it
helps.

One question it helped: "What is the median plasma half-life of POMALYST in
patients with multiple myeloma (MM) or Kaposi's sarcoma (KS)?"
[Dense search](dense-search.md) put a passage about a clinical trial first:
the right drug, but not the answer. After reranking, the passage with the
half-life moved from 15th to 1st.
