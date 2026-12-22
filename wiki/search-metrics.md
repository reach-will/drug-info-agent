# Search metrics

**In short:** three ways to score a search against the
[gold passages](drug-labels-and-gold-passages.md#gold-passages).

- **Recall@k:** of the passages that answer a question, the share that
  search put in its top k results.
- **Hit rate@k:** did at least one of them make the top k? Yes or no per
  question, averaged.
- **MRR (mean reciprocal rank):** 1 / the rank of the first one, averaged.
  First place scores 1, second 0.5, third 0.33.

## Learn it from

1. [Evidently AI: Precision and recall at K](https://www.evidentlyai.com/ranking-metrics/precision-recall-at-k)
   Start here. Read "Recall at K". It has a worked example and figures. It
   talks about recommendations, but the idea is the same for search.
2. [Pinecone: Evaluation measures in information retrieval](https://www.pinecone.io/learn/offline-evaluation/)
   Read "Recall@K" for diagrams and its weak spot: it ignores the order
   inside the top k. The later sections cover MRR and NDCG, which don't.

3. [LLM Zoomcamp, module 4: Evaluation](https://github.com/DataTalksClub/llm-zoomcamp/tree/main/04-evaluation)
   The course this project follows. It scores retrieval with hit rate and
   MRR.

1 and 2 opened on 2026-12-16, 3 on 2026-12-19.

## Check yourself

From the
[AI Engineering Field Guide's interview questions](https://github.com/alexeygrigorev/ai-engineering-field-guide/blob/main/interview/questions/questions.md):

- "How do you evaluate a RAG pipeline? What metrics would you use? (NDCG,
  MRR, precision@k, recall)"

And one about this project: why can a multi-hop question never reach
recall@1 = 1? (It has two [gold passages](drug-labels-and-gold-passages.md),
and one result can't hold both.)

## In this project

- **[Search across all drug labels](one-or-all-drug-labels.md) uses
  hit rate and MRR**, as in the
  course (since 2026-12-21). Recall@k has a hidden ceiling here: a question
  with 2 gold passages can't score more than 0.5 at k = 1, so a perfect
  search would score only 0.834 at 1 on factual questions. Hit rate and MRR
  can reach 1.
  What the switch hides:
  [decision 0010](../docs/decisions/0010-hit-rate-and-mrr.md).
- **Recall@k stays only for reproducing the [paper](fdarxbench.md)**, inside each question's
  own drug label, because that's what the paper reports.
- We report k = 1, 5 and 10. At 1, only the very first result counts. At 10,
  it's closer to an agent that reads several results.

### A worked example from our tests

Two multi-hop questions, each with 2 gold passages:

| Question | Gold | Top result | Recall@1 |
|---|---|---|---|
| q1 | 0, 1 | 0 | 1 of 2 = 0.5 |
| q2 | 2, 3 | 9 | 0 of 2 = 0 |

Recall@1 = (0.5 + 0) / 2 = 0.25. This exact case is in
[`tests/test_within_label.py`](../tests/test_within_label.py).

For hit rate and MRR, take one multi-hop question with gold passages
ranked 2nd and 3rd: hit rate@1 = 0, hit rate@5 = 1 (one is enough), and
MRR = 1/2 = 0.5. That case is in
[`tests/test_across_labels.py`](../tests/test_across_labels.py).

### Two levels: drug label and passage

Across all drug labels, each question is scored twice, to show which step
fails:

- **Label-finding:** is the question's own drug label in the top k drug
  labels? Each drug label is ranked by its best passage. There's one right
  answer, so this is simply "found or not".
- **Passage-finding:** hit rate and MRR on passages, with passages from
  every drug label competing.

### Code

- [`within_label.py`](../src/drug_info_agent/within_label.py):
  `score_by_task()` scores each question type with ranx. ranx calls the gold
  passages "qrels" and the ranked results a search returned a "run".
- [`across_labels.py`](../src/drug_info_agent/across_labels.py):
  `score_both()` and `to_label_run()` for the two levels.
