from types import SimpleNamespace

import pytest

import judge


def test_build_judge_configures_from_env(monkeypatch):
    monkeypatch.setenv("JUDGE_PROVIDER", "qwen")
    monkeypatch.setenv("QWENCLOUD_API_KEY", "test-key")
    monkeypatch.setenv("QWENCLOUD_API_BASE", "https://example.test/v1")
    j = judge.build_judge()
    assert isinstance(j, judge.OpenAICompatibleJudge)
    assert j.get_model_name() == "qwen3.7-plus"
    assert j.base_url == "https://example.test/v1"


def test_build_judge_requires_keys(monkeypatch):
    monkeypatch.setenv("JUDGE_PROVIDER", "qwen")
    monkeypatch.delenv("QWENCLOUD_API_KEY", raising=False)
    monkeypatch.delenv("QWENCLOUD_API_BASE", raising=False)
    with pytest.raises(RuntimeError):
        judge.build_judge()


def test_judge_run_reuses_saved_answers_and_flags_review(monkeypatch):
    class FakeMetric:
        def __init__(self, name):
            self.name = name
            self.score = 0.0
            self.reason = ""

        def measure(self, tc):
            if self.name == "ClinicalAccuracyAndSafety":
                self.score = 0.9 if "174 mg" in tc.actual_output else 0.55
                self.reason = "checked"
            else:
                self.score = 0.95
                self.reason = "grounded"

    monkeypatch.setattr(
        judge, "make_metrics", lambda j: (FakeMetric("ClinicalAccuracyAndSafety"), FakeMetric("Groundedness"))
    )
    saved_run = {
        "run": {"id": "2026-12-23_00-00-00"},
        "questions": [
            {
                "id": "q1",
                "type": "answerable",
                "question": "Strengths?",
                "answer": "174 mg (DrugA, passage 0).",
                "result": "pass",
                "passages_found": [{"drug_name": "DrugA", "set_id": "s1", "passage": 0}],
            },
            {
                "id": "q2",
                "type": "not_covered",
                "question": "Gluten?",
                "answer": "Not in label.",
                "result": "pass",
                "read_by_hand": True,
                "passages_found": [],
            },
        ],
    }
    questions = {
        "q1": {"expected": "174 mg."},
        "q2": {"expected": "Says not in label."},
    }
    labels = {"s1": SimpleNamespace(passages=("Strength: 174 mg.",))}
    fake_judge = judge.OpenAICompatibleJudge("qwen3.7-plus", "k", "https://x")

    out = judge.judge_run(saved_run, questions, labels, fake_judge)
    assert out["total"] == {"judged": 2, "judge_pass": 1, "needs_human_review": 1}
    assert out["questions"][0]["judge_pass"] is True
    assert out["questions"][0]["needs_human_review"] is False
    assert out["questions"][1]["judge_pass"] is False
    assert out["questions"][1]["needs_human_review"] is True


def test_compare_with_human_computes_agreement():
    judged = {
        "questions": [
            {"id": "q1", "judge_pass": True},
            {"id": "q2", "judge_pass": False},
        ]
    }
    human = {
        "q1": {"human_pass": True, "note": "good"},
        "q2": {"human_pass": True, "note": "actually fine"},
    }
    comp = judge.compare_with_human(judged, human)
    assert comp["compared"] == 2
    assert comp["agreements"] == 1
    assert comp["agreement_rate"] == 0.5
    assert len(comp["disagreements"]) == 1
    assert comp["disagreements"][0]["id"] == "q2"


def test_judge_run_includes_sql_rows_in_retrieval_context(monkeypatch):
    seen_contexts = []

    class FakeMetric:
        def __init__(self, name):
            self.name = name
            self.score = 1.0
            self.reason = "ok"

        def measure(self, tc):
            if self.name == "Groundedness":
                seen_contexts.append(tc.retrieval_context)

    monkeypatch.setattr(
        judge, "make_metrics", lambda j: (FakeMetric("ClinicalAccuracyAndSafety"), FakeMetric("Groundedness"))
    )
    saved_run = {
        "run": {"id": "2026-12-23_00-00-01"},
        "questions": [
            {
                "id": "r1",
                "type": "recall",
                "question": "Recalls for Niacin?",
                "answer": "D-0587-2026 exact_product 2026-06-17.",
                "result": "pass",
                "passages_found": [
                    {
                        "source": "recall",
                        "recall_number": "D-0587-2026",
                        "status": "Ongoing",
                        "report_date": "2026-06-17",
                        "match_type": "exact_product",
                    },
                    {
                        "source": "tool_note",
                        "note": "FDA does not update a recall's status after classifying it.",
                    },
                ],
            }
        ],
    }
    out = judge.judge_run(
        saved_run,
        {"r1": {"expected": "D-0587-2026"}},
        {},
        judge.OpenAICompatibleJudge("qwen3.8-flash", "k", "https://x"),
    )
    assert out["questions"][0]["groundedness_score"] == 1.0
    assert len(seen_contexts) == 1
    assert seen_contexts[0][0].startswith("[openFDA recall] ")
    assert "D-0587-2026" in seen_contexts[0][0]
    assert seen_contexts[0][1] == "[tool note] FDA does not update a recall's status after classifying it."
