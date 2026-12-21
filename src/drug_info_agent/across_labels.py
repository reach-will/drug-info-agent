"""Search all drug labels at once, as a real user's question would need.

Two scores per question:
- label-finding: is the question's own drug label among the top k labels?
- passage-finding: is a gold passage among the top k passages?

Both use hit rate and MRR, as in the LLM Zoomcamp course.

Passage ids are "<set_id>:<passage number>", so they are unique across
drug labels.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable

from drug_info_agent.bm25 import BM25Index
from drug_info_agent.data import DrugLabel, Question
from drug_info_agent.within_label import score_by_task

Run = dict[str, dict[str, float]]

# Hit rate@k: share of questions with a right result in the top k.
# MRR@10: mean of 1/rank of the first right result (0 if not in the top 10).
METRICS = ["hit_rate@1", "hit_rate@5", "hit_rate@10", "mrr@10"]


def passage_id(set_id: str, number: int) -> str:
    return f"{set_id}:{number}"


def set_id_of(pid: str) -> str:
    return pid.rsplit(":", 1)[0]


def bm25_search(
    drug_labels: dict[str, DrugLabel],
    set_ids: list[str],
    questions: list[Question],
    k: int,
) -> Run:
    """Rank the passages of the given drug labels with one BM25 index."""
    ids, texts = [], []
    for set_id in set_ids:
        for n, text in enumerate(drug_labels[set_id].passages):
            ids.append(passage_id(set_id, n))
            texts.append(text)
    results = BM25Index(texts).search([q.text for q in questions], k)
    return {
        q.qid: {ids[i]: score for i, score in hits}
        for q, hits in zip(questions, results)
    }


# A search function ranks the passages of the given drug labels
# (drug_labels, set_ids, questions, k) -> Run. BM25 and dense both fit.
Search = Callable[[dict[str, DrugLabel], list[str], list[Question], int], Run]


def search_all(
    drug_labels: dict[str, DrugLabel],
    questions: list[Question],
    k: int = 100,
    search: Search = bm25_search,
) -> Run:
    """Rank passages from every drug label."""
    return search(drug_labels, list(drug_labels), questions, k)


class DrugNameMatcher:
    """Finds the drug labels whose drug name appears in a question."""

    def __init__(self, drug_labels: dict[str, DrugLabel]):
        self._names = [
            (set_id, name := label.drug_name.lower(),
             re.compile(rf"(?<!\w){re.escape(name)}(?!\w)"))
            for set_id, label in drug_labels.items()
        ]

    def __call__(self, text: str) -> list[str]:
        text = text.lower()
        # The substring check is a fast pre-filter; the regex then requires
        # whole words, so "Aspirin" doesn't match "aspirins".
        return [
            set_id
            for set_id, name, pattern in self._names
            if name in text and pattern.search(text)
        ]


def search_named_drugs(
    drug_labels: dict[str, DrugLabel],
    questions: list[Question],
    k: int = 100,
    search: Search = bm25_search,
) -> Run:
    """Baseline: search only drug labels named in the question.

    If the question names no drug, search all drug labels.
    """
    match = DrugNameMatcher(drug_labels)
    groups = defaultdict(list)
    for q in questions:
        groups[tuple(match(q.text)) or tuple(drug_labels)].append(q)
    run = {}
    for set_ids, group in groups.items():
        run.update(search(drug_labels, list(set_ids), group, k))
    return run


def to_label_run(run: Run) -> Run:
    """Rank drug labels by their best passage's score."""
    label_run = {}
    for qid, hits in run.items():
        best = {}
        for pid, score in hits.items():
            set_id = set_id_of(pid)
            best[set_id] = max(score, best.get(set_id, score))
        label_run[qid] = best
    return label_run


def score_both(
    questions: list[Question], run: Run
) -> dict[str, dict[str, dict[str, float]]]:
    """Label-finding and passage-finding hit rate and MRR, per task."""
    return {
        "label": score_by_task(
            questions, to_label_run(run), lambda q: [q.set_id], METRICS
        ),
        "passage": score_by_task(
            questions,
            run,
            lambda q: [passage_id(q.set_id, g) for g in q.gold],
            METRICS,
        ),
    }
