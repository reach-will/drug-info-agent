"""Search inside each question's own label, as in the FDARxBench paper."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable

from ranx import Qrels, Run, evaluate

from drug_info_agent.bm25 import BM25Index
from drug_info_agent.data import DrugLabel, Question

# The paper reports recall@k, so the reproduction uses it too.
METRICS = ["recall@1", "recall@5", "recall@10"]

# FDARxBench paper, Table 3, BM25 row.
PAPER_BM25 = {
    "factual": {"recall@1": 0.558, "recall@5": 0.748, "recall@10": 0.797},
    "multihop": {"recall@1": 0.355, "recall@5": 0.778, "recall@10": 0.883},
}


def search_within_label(
    drug_labels: dict[str, DrugLabel], questions: list[Question], k: int = 10
) -> dict[str, dict[str, float]]:
    """Rank each question's label passages; return {qid: {passage: score}}."""
    by_label = defaultdict(list)
    for q in questions:
        by_label[q.set_id].append(q)
    run = {}
    for set_id, group in by_label.items():
        index = BM25Index(drug_labels[set_id].passages)
        results = index.search([q.text for q in group], k)
        for q, hits in zip(group, results):
            run[q.qid] = {str(i): score for i, score in hits}
    return run


def _passage_numbers(q: Question) -> list[str]:
    return [str(g) for g in q.gold]


def score_by_task(
    questions: list[Question],
    run: dict[str, dict[str, float]],
    gold_ids: Callable[[Question], list[str]] = _passage_numbers,
    metrics: list[str] = METRICS,
) -> dict[str, dict[str, float]]:
    """Scores per task, over questions that have gold passages.

    gold_ids gives the ids a question's results are checked against; by
    default its gold passage numbers inside its own drug label. metrics are
    ranx metric names; by default the paper's recall@k.
    """
    scores = {}
    tasks = sorted({q.task for q in questions if q.gold})
    for task in tasks:
        group = [q for q in questions if q.task == task and q.gold]
        qrels = Qrels({q.qid: dict.fromkeys(gold_ids(q), 1) for q in group})
        # ranx needs at least one result per query.
        task_run = Run({q.qid: run.get(q.qid) or {"-1": 0.0} for q in group})
        scores[task] = {
            m: float(v) for m, v in evaluate(qrels, task_run, metrics).items()
        }
    return scores
