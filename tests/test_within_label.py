import pytest

from drug_label_assistant import data
from drug_label_assistant.bm25 import BM25Index
from drug_label_assistant.data import DrugLabel, Question
from drug_label_assistant.within_label import (
    PAPER_BM25,
    score_by_task,
    search_within_label,
)

needs_data = pytest.mark.skipif(
    not (data.DRUG_LABELS_PATH.exists() and data.QUESTIONS_PATH.exists()),
    reason="run scripts/download_data.py first",
)


def question(qid, task, gold, set_id="a", text="?"):
    return Question(qid, task, set_id, text, tuple(gold), ())


def test_bm25_ranks_the_matching_passage_first():
    index = BM25Index([
        "Store at room temperature.",
        "Reduce the dose in patients with renal impairment.",
        "Common adverse reactions include headache.",
    ])
    [hits] = index.search(["dose for renal impairment"], k=10)
    assert hits[0][0] == 1
    assert len(hits) == 3  # k is capped at the number of passages


def test_search_stays_inside_each_questions_label():
    drug_labels = {
        "a": DrugLabel("a", "A", ("headache is common", "store cold")),
        "b": DrugLabel("b", "B", ("rash is common", "headache is rare")),
    }
    qs = [question("q1", "factual", [0], "a", "headache"),
          question("q2", "factual", [1], "b", "headache")]
    run = search_within_label(drug_labels, qs, k=1)
    assert run["q1"].keys() == {"0"}
    assert run["q2"].keys() == {"1"}


def test_recall_is_the_share_of_gold_passages_found():
    qs = [question("q1", "multihop", [0, 1]),
          question("q2", "multihop", [2, 3])]
    run = {"q1": {"0": 2.0, "5": 1.0},  # finds 1 of 2 at k=1
           "q2": {"9": 2.0, "8": 1.0}}  # finds none
    scores = score_by_task(qs, run)["multihop"]
    assert scores["recall@1"] == pytest.approx(0.25)
    assert scores["recall@5"] == pytest.approx(0.25)


def test_questions_without_results_score_zero():
    scores = score_by_task([question("q1", "factual", [0])], {})
    assert scores["factual"]["recall@10"] == 0


@needs_data
def test_reproduces_the_papers_bm25_scores():
    drug_labels = data.load_drug_labels()
    qs = [q for q in data.load_questions() if q.gold]
    scores = score_by_task(qs, search_within_label(drug_labels, qs))
    for task, paper in PAPER_BM25.items():
        for metric, value in paper.items():
            assert scores[task][metric] == pytest.approx(value, abs=0.005)
