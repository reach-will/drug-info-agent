import numpy as np

from drug_info_agent.data import DrugLabel
from drug_info_agent.hybrid import HybridPassageSearch, fuse_runs, rrf_fuse

LABELS = {
    "a": DrugLabel("a", "Aspirin", ("bleeding risk with NSAIDs", "store cool dry")),
    "b": DrugLabel("b", "Ibuprofen", ("back pain relief tablets", "take with food")),
}


class FakeEncoder:
    def passages(self, texts):
        words = ["bleeding", "store", "pain", "food"]
        return np.array([[float(w in t) for w in words] for t in texts], dtype=np.float32)

    def queries(self, texts, cache=True):
        return self.passages(texts)


def test_rrf_fuse_ranks_shared_items_first():
    fused = rrf_fuse([["a:0", "a:1", "b:0"], ["b:0", "a:0", "b:1"]], k=60, top_n=2)
    assert [pid for pid, _ in fused] == ["a:0", "b:0"]


def test_fuse_runs_combines_offline_runs():
    bm25 = {"q1": {"a:1": 5.0, "a:0": 2.0}}
    dense = {"q1": {"a:0": 0.9, "b:1": 0.8}}
    fused = fuse_runs([bm25, dense], k=60, top_n=2)
    assert list(fused["q1"])[0] == "a:0"
    assert len(fused["q1"]) == 2


def test_hybrid_passage_search_filters_by_drug_name():
    search = HybridPassageSearch(LABELS, FakeEncoder(), candidates=5)
    hits = search("food pain", k=2, drug_name="Ibuprofen")
    assert all(label.set_id == "b" for label, _ in hits)
    assert search("pain", k=2, drug_name="Nonexistent") == []
