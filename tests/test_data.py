import json
from collections import Counter

import pytest

from drug_label_assistant import data

has_data = data.DRUG_LABELS_PATH.exists() and data.QUESTIONS_PATH.exists()
needs_data = pytest.mark.skipif(
    not has_data, reason="run scripts/download_data.py first"
)


def write_jsonl(path, records):
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")


def test_load_labels_skips_records_without_id_or_passages(tmp_path):
    path = tmp_path / "labels.jsonl"
    write_jsonl(path, [
        {"set_id": "a", "drug_name": "A", "chunks": ["p0", "p1"]},
        {"set_id": "", "drug_name": "tmp", "chunks": []},
        {"set_id": "b", "drug_name": "B", "chunks": []},
    ])
    drug_labels = data.load_drug_labels(path)
    assert list(drug_labels) == ["a"]
    assert drug_labels["a"].passages == ("p0", "p1")


def test_load_questions_keeps_gold_order_and_drops_repeats(tmp_path):
    path = tmp_path / "qa.jsonl"
    write_jsonl(path, [
        {"qid": "q1", "task": "multihop", "set_id": "a", "question": "?",
         "context": [{"doc_chunk_index": 3, "text": "x"},
                     {"doc_chunk_index": 1, "text": "y"},
                     {"doc_chunk_index": 3, "text": "x"}]},
        {"qid": "q2", "task": "refusal", "set_id": "a", "question": "?",
         "context": []},
    ])
    q1, q2 = data.load_questions(path)
    assert q1.gold == (3, 1)
    assert q1.gold_texts == ("x", "y")
    assert q2.gold == ()


@pytest.fixture(scope="module")
def real():
    return data.load_drug_labels(), data.load_questions()


@needs_data
def test_real_data_counts(real):
    drug_labels, questions = real
    assert len(drug_labels) == 699  # the paper says 700
    tasks = Counter(q.task for q in questions)
    assert tasks == {"factual": 9875, "multihop": 3398, "refusal": 3934}
    assert all(q.set_id in drug_labels for q in questions)
    assert all(not q.gold for q in questions if q.task == "refusal")
    assert all(len(q.gold) == 2 for q in questions if q.task == "multihop")


def normalize(text):
    return " ".join(text.split()).lower()


@needs_data
def test_gold_numbers_point_to_the_quoted_text(real):
    drug_labels, questions = real
    misses = 0
    for q in questions:
        passages = drug_labels[q.set_id].passages
        for i, quoted in zip(q.gold, q.gold_texts):
            assert 0 <= i < len(passages)
            want, got = normalize(quoted), normalize(passages[i])
            if not (want in got or got in want or want[:80] in got):
                misses += 1
    # In the benchmark itself, 88 multi-hop gold numbers point to the wrong
    # passage (85 of them one too far). They are kept as-is to match the
    # paper.
    assert misses == 88
