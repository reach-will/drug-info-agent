import asyncio

import pytest

import run_questions
from run_questions import has_fact, outcome, score, sources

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
    row = asyncio.run(run_questions.run_question(question, asyncio.Semaphore(1)))
    assert row["result"] == "error"
    assert row["why"] == ["RuntimeError: busy"]


def test_the_agent_is_told_every_outcome_line():
    from drug_info_agent.agent import INSTRUCTION

    for line in run_questions.EXPECTED_OUTCOME.values():
        assert f"Outcome: {line}\n" in INSTRUCTION
