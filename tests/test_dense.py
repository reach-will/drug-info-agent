import numpy as np
import pytest

from drug_info_agent.across_labels import search_all, search_named_drugs
from drug_info_agent.data import DrugLabel, Question
from drug_info_agent.dense import DenseSearch, Encoder, PassageSearch, top_k

DRUG_LABELS = {
    "a": DrugLabel("a", "Aspirin", ("bleeding", "storage")),
    "b": DrugLabel("b", "Ibuprofen", ("bleeding", "food")),
}

# One axis per word, so tests don't need a model.
WORDS = ["bleeding", "storage", "food"]


class FakeEncoder:
    def passages(self, texts):
        return np.array([[float(w in t) for w in WORDS] for t in texts])

    def queries(self, texts, cache=True):
        return self.passages(texts)


def question(qid, set_id, text):
    return Question(qid, "factual", set_id, text, (0,), ())


def test_top_k_sorts_by_score_and_caps_k():
    passages = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])
    [hits] = top_k(np.array([[0.0, 1.0]]), passages, k=10)
    assert [i for i, _ in hits] == [1, 2, 0]
    assert hits[0][1] == pytest.approx(1.0)


def test_dense_search_plugs_into_both_across_label_searches():
    qs = [question("q1", "a", "Aspirin storage"), question("q2", "b", "food")]
    dense = DenseSearch(DRUG_LABELS, qs, FakeEncoder())

    run = search_all(DRUG_LABELS, qs, k=1, search=dense)
    assert run == {"q1": {"a:1": 1.0}, "q2": {"b:1": 1.0}}

    run = search_named_drugs(DRUG_LABELS, qs, search=dense)
    assert set(run["q1"]) == {"a:0", "a:1"}  # only Aspirin's drug label
    assert set(run["q2"]) == {"a:0", "a:1", "b:0", "b:1"}  # no drug named


def test_passage_search_returns_the_drug_label_and_passage_number():
    search = PassageSearch(DRUG_LABELS, FakeEncoder())
    assert search("food", k=1) == [(DRUG_LABELS["b"], 1)]


def test_passage_search_filters_by_drug_name():
    search = PassageSearch(DRUG_LABELS, FakeEncoder())
    assert search("food", k=5, drug_name="aspirin") == [
        (DRUG_LABELS["a"], 0),
        (DRUG_LABELS["a"], 1),
    ]
    assert search("food", k=5, drug_name="Aspirin 81 mg") == [
        (DRUG_LABELS["a"], 0),
        (DRUG_LABELS["a"], 1),
    ]
    assert search("food", k=5, drug_name="Ozempic") == []


def test_encoder_finds_the_matching_passage_and_caches(tmp_path):
    pytest.importorskip("sentence_transformers")
    encoder = Encoder(cache_dir=tmp_path)
    passages = encoder.passages([
        "Store at room temperature away from light.",
        "Reduce the dose in patients with kidney problems.",
    ])
    query = encoder.queries(["How much should someone with renal impairment take?"])
    assert top_k(query, passages, k=1)[0][0][0] == 1
    assert len(list(tmp_path.glob("*.npy"))) == 2
    encoder.queries(["A chat question"], cache=False)
    assert len(list(tmp_path.glob("*.npy"))) == 2
    assert np.array_equal(encoder.passages([
        "Store at room temperature away from light.",
        "Reduce the dose in patients with kidney problems.",
    ]), passages)
