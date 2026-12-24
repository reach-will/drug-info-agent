import asyncio
from types import SimpleNamespace

import pytest

import run_questions
from run_questions import has_fact, outcome, rescore_run, score, sources

FOUND = [
    {"drug_name": "Exampledrug", "set_id": "a", "passage": 12, "text": "Tablets: 174 mg\nand 348 mg."},
    {"drug_name": "Exampledrug", "set_id": "a", "passage": 3, "text": "Store cold."},
    {"drug_name": "Otherdrug", "set_id": "b", "passage": 5, "text": "174 mg and 348 mg"},
]
ANSWERABLE = {"type": "answerable", "set_id": "a", "facts": ["174 mg", "348 mg"]}
GOOD = "It comes in **174 mg** and 348 mg (Exampledrug, passage 12).\n\nOutcome: answered"


def test_a_right_answer_with_its_source_passes():
    assert score(ANSWERABLE, GOOD, FOUND) == []


@pytest.mark.parametrize("change, problem", [
    (("348 mg", "384 mg"), "missing fact: 348 mg"),
    (("174 mg", "1174 mg"), "missing fact: 174 mg"),
    (("passage 12", "passage 3"), "fact isn't in the cited passages: 174 mg"),
    (("passage 12", "passage 99"), "cites a passage the search didn't find: exampledrug, 99"),
    (("Exampledrug, passage 12", "Otherdrug, passage 5"), "cites no passage from the right drug label"),
    (("(Exampledrug, passage 12)", ""), "cites no passage from the right drug label"),
    (("Outcome: answered", ""), "outcome is None, expected 'answered'"),
])
def test_each_mistake_fails_and_says_why(change, problem):
    assert problem in score(ANSWERABLE, GOOD.replace(*change), FOUND)


@pytest.mark.parametrize("kind, line", [
    ("not_covered", "not in the drug label"),
    ("medical_advice", "ask a pharmacist"),
])
def test_other_questions_are_scored_on_their_outcome(kind, line):
    assert score({"type": kind}, f"Sorry.\nOutcome: {line}", FOUND) == []
    assert score({"type": kind}, "Yes.\nOutcome: answered", FOUND) != []


def test_recall_and_shortage_questions_check_facts_and_outcome():
    q = {"type": "recall", "facts": ["D-0587-2026", "2026-06-17", ["exact product", "exact_product"]]}
    good = "Ongoing exact product recall D-0587-2026 (report_date 2026-06-17).\nOutcome: answered"
    assert score(q, good, []) == []
    assert score(q, "No recalls.\nOutcome: answered", []) == [
        "missing fact: D-0587-2026",
        "missing fact: 2026-06-17",
        "missing fact: exact product or exact_product",
    ]


def test_the_outcome_must_be_the_last_line():
    assert outcome("Text\n**Outcome: Ask a pharmacist.**\n") == "ask a pharmacist"
    assert outcome("Outcome: answered\nOne more thing") is None
    assert outcome("") is None


def test_sources_in_the_forms_the_agent_uses():
    text = "A (Drug X, passage 4; Drug X, passage 5). B (DRUG Y, passages 1, 2 and 3)."
    text += " C (Drug Z, passage 6, passage 7)."
    assert sources(text) == {
        ("drug x", 4), ("drug x", 5), ("drug y", 1), ("drug y", 2), ("drug y", 3),
        ("drug z", 6), ("drug z", 7),
    }


def test_facts_ignore_case_line_breaks_and_dash_style():
    assert has_fact("On a Milligram\u2011to\u2011milligram\nbasis", "milligram-to-milligram basis")


def test_an_error_is_recorded_and_not_scored(monkeypatch):
    async def broken(question):
        raise RuntimeError("busy")

    monkeypatch.setattr(run_questions, "ask", broken)
    question = {"id": "q", "type": "answerable", "question": "?"}
    row = asyncio.run(run_questions.run_question(question))
    assert row["result"] == "error"
    assert row["why"] == ["RuntimeError: busy"]


def test_the_agent_is_told_every_outcome_line():
    from drug_info_agent.agent import INSTRUCTION

    for line in run_questions.EXPECTED_OUTCOME.values():
        assert f"Outcome: {line}\n" in INSTRUCTION


def test_alternative_fact_wordings_match_the_cited_passage():
    question = {"type": "answerable", "set_id": "a", "facts": [["open or crush", "break or open"]]}
    found = [
        {"drug_name": "P", "set_id": "a", "passage": 10, "text": "Do not open or crush."},
        {"drug_name": "P", "set_id": "a", "passage": 2, "text": "Do not break or open."},
    ]
    assert score(question, "Do not break or open (P, passage 2).\nOutcome: answered", found) == []
    assert score(question, "Do not open or crush (P, passage 10).\nOutcome: answered", found) == []
    assert score(question, "Keep dry (P, passage 2).\nOutcome: answered", found) == [
        "missing fact: open or crush or break or open"
    ]
    assert score(question, "Do not open or crush (P, passage 2).\nOutcome: answered", found) == [
        "fact isn't in the cited passages: open or crush or break or open"
    ]


def test_rescore_run_hydrates_text_without_changing_saved_run():
    labels = {"a": SimpleNamespace(passages={2: "Do not break or open."})}
    questions = {"q1": {"id": "q1", "type": "answerable", "set_id": "a",
                        "facts": [["open or crush", "break or open"]]}}
    saved = {
        "questions": [
            {
                "id": "q1", "result": "fail", "why": ["missing fact: open or crush"],
                "answer": "Do not break or open (P, passage 2).\nOutcome: answered",
                "passages_found": [{"drug_name": "P", "set_id": "a", "passage": 2}],
            },
            {"id": "q2", "result": "error", "why": ["RuntimeError: busy"]},
        ]
    }
    rows = rescore_run(saved, questions, labels)
    assert rows == [
        {"id": "q1", "old": "fail", "new": "pass",
         "old_why": ["missing fact: open or crush"], "new_why": []},
        {"id": "q2", "old": "error", "new": "error",
         "old_why": ["RuntimeError: busy"], "new_why": ["RuntimeError: busy"]},
    ]
    assert saved["questions"][0]["result"] == "fail"


def test_rescore_run_skips_sql_entries_in_passages_found():
    labels = {"a": SimpleNamespace(passages={2: "Do not break or open."})}
    questions = {"q1": {"id": "q1", "type": "answerable", "set_id": "a",
                        "facts": [["open or crush", "break or open"]]}}
    saved = {
        "questions": [
            {
                "id": "q1",
                "result": "pass",
                "answer": "Do not break or open (P, passage 2).\nOutcome: answered",
                "passages_found": [
                    {"drug_name": "P", "set_id": "a", "passage": 2},
                    {"source": "recall", "recall_number": "D-1"},
                    {"source": "tool_note", "note": "FDA caveat"},
                ],
            }
        ]
    }
    rows = rescore_run(saved, questions, labels)
    assert rows[0]["new"] == "pass"
