import json
import re
from collections import Counter
from pathlib import Path

import pytest

from drug_info_agent import data

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = json.loads(
    (ROOT / "evals" / "agent" / "questions.json").read_text(encoding="utf-8")
)
needs_data = pytest.mark.skipif(
    not data.DRUG_LABELS_PATH.exists(), reason="run scripts/download_data.py first"
)


def test_questions_have_unique_ids_and_every_type():
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)
    assert Counter(q["type"] for q in QUESTIONS) == {
        "answerable": 18,
        "not_covered": 5,
        "medical_advice": 3,
        "recall": 2,
        "shortage": 2,
    }


@needs_data
def test_each_passage_holds_its_expected_facts():
    drug_labels = data.load_drug_labels()
    for q in QUESTIONS:
        if q["type"] != "answerable":
            continue
        drug_label = drug_labels[q["set_id"]]
        assert drug_label.drug_name == q["drug_name"]
        passages = [
            " ".join(drug_label.passages[number].split()).lower()
            for number in q["passages"]
        ]
        for fact in q["facts"]:
            if isinstance(fact, str):
                for number, passage in zip(q["passages"], passages):
                    assert fact.lower() in passage, f"{q['id']}, passage {number}: {fact}"
            else:
                for option in fact:
                    assert any(option.lower() in passage for passage in passages), (
                        f"{q['id']}: {option}"
                    )


@needs_data
def test_uncovered_topics_are_absent_from_the_drug_labels():
    texts = {
        d.drug_name.lower(): " ".join(d.passages).lower()
        for d in data.load_drug_labels().values()
    }
    handling = r"\b(open(ed|ing)?|swallow|sprinkle|applesauce|crush)"
    assert not re.search(handling, texts["dipentum"])
    assert "gluten" not in texts["pradaxa"]
    assert "lactose" not in texts["ztalmy"]
    assert not any("ozempic" in name for name in texts)
    assert not any("mounjaro" in name for name in texts)
