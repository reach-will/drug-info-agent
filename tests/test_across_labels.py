import pytest

from drug_info_agent import data
from drug_info_agent.across_labels import (
    METRICS,
    DrugNameMatcher,
    score_both,
    search_all,
    search_named_drugs,
    to_label_run,
)
from drug_info_agent.data import DrugLabel, Question
from drug_info_agent.within_label import score_by_task, search_within_label

needs_data = pytest.mark.skipif(
    not (data.DRUG_LABELS_PATH.exists() and data.QUESTIONS_PATH.exists()),
    reason="run scripts/download_data.py first",
)

DRUG_LABELS = {
    "a": DrugLabel("a", "Aspirin", ("aspirin may cause bleeding", "store cold")),
    "b": DrugLabel("b", "Ibuprofen", ("ibuprofen may cause bleeding", "take with food")),
}


def question(qid, set_id, text, gold=(0,), task="factual"):
    return Question(qid, task, set_id, text, tuple(gold), ())


def test_search_all_returns_passages_from_every_drug_label():
    [hits] = search_all(DRUG_LABELS, [question("q", "a", "bleeding")]).values()
    top_two = sorted(hits, key=hits.get, reverse=True)[:2]
    assert set(top_two) == {"a:0", "b:0"}


def test_drug_name_match_ignores_case_and_needs_whole_words():
    match = DrugNameMatcher(DRUG_LABELS)
    assert match("Does ASPIRIN cause bleeding?") == ["a"]
    assert match("Aspirins and ibuprofen") == ["b"]
    assert match("What causes bleeding?") == []


def test_named_drug_search_stays_inside_named_drug_labels():
    qs = [question("q1", "a", "Does aspirin cause bleeding?"),
          question("q2", "b", "What causes bleeding?")]
    run = search_named_drugs(DRUG_LABELS, qs)
    assert set(run["q1"]) == {"a:0", "a:1"}
    assert "b:0" in run["q2"]  # no drug named: search everything


def test_drug_label_score_is_its_best_passage_score():
    run = {"q": {"a:0": 1.0, "b:1": 3.0, "a:1": 2.0}}
    assert to_label_run(run) == {"q": {"a": 2.0, "b": 3.0}}


def test_label_and_passage_finding_are_scored_separately():
    q = question("q", "a", "?", gold=(1,))
    # Right drug label first, but the wrong passage inside it.
    scores = score_both([q], {"q": {"a:0": 2.0, "b:1": 1.0}})
    assert scores["label"]["factual"]["hit_rate@1"] == 1
    assert scores["passage"]["factual"]["hit_rate@1"] == 0


def test_hit_rate_needs_one_gold_passage_and_mrr_uses_the_first():
    q = question("q", "a", "?", gold=(0, 1), task="multihop")
    # Gold passages at ranks 2 and 3.
    run = {"q": {"b:0": 3.0, "a:1": 2.0, "a:0": 1.0}}
    scores = score_both([q], run)["passage"]["multihop"]
    assert scores["hit_rate@1"] == 0
    assert scores["hit_rate@5"] == 1  # one gold passage is enough
    assert scores["mrr@10"] == pytest.approx(0.5)  # first one at rank 2


@needs_data
def test_most_questions_name_their_own_drug():
    drug_labels = data.load_drug_labels()
    match = DrugNameMatcher(drug_labels)
    qs = [q for q in data.load_questions() if q.gold]
    assert sum(q.set_id in match(q.text) for q in qs) == 11485


@needs_data
def test_searching_all_drug_labels_is_harder_than_one():
    drug_labels = data.load_drug_labels()
    qs = [q for q in data.load_questions() if q.gold][::20]  # 1 in 20, for speed
    across = score_both(qs, search_all(drug_labels, qs))["passage"]
    within = score_by_task(
        qs, search_within_label(drug_labels, qs), metrics=METRICS
    )
    for task in within:
        assert across[task]["mrr@10"] < within[task]["mrr@10"]
