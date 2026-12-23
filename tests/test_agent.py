from drug_info_agent import agent
from drug_info_agent.data import DrugLabel

LABEL = DrugLabel("set-1", "Exampledrug", ("Store cold.", "Take with food."))


def test_search_tool_returns_what_a_source_needs(monkeypatch):
    calls = []

    def search(query, k, drug_name=""):
        calls.append((query, k, drug_name))
        return [(LABEL, 1)] if not drug_name or drug_name == "Exampledrug" else []

    monkeypatch.setattr(agent, "_search", lambda: search)
    assert agent.search_drug_labels("Exampledrug food", drug_name="Exampledrug") == {
        "passages": [
            {
                "drug_name": "Exampledrug",
                "set_id": "set-1",
                "passage": 1,
                "text": "Take with food.",
            }
        ]
    }
    assert agent.search_drug_labels("Ozempic strengths", drug_name="Ozempic") == {
        "passages": [],
        "note": "No drug label found for 'Ozempic'.",
    }
    assert calls == [
        ("Exampledrug food", agent.PASSAGES_PER_SEARCH, "Exampledrug"),
        ("Ozempic strengths", agent.PASSAGES_PER_SEARCH, "Ozempic"),
    ]


def test_agent_uses_the_chosen_model_and_only_the_search_tool():
    assert [sub.name for sub in agent.root_agent.sub_agents] == [
        "lookup_agent",
        "answer_agent",
    ]
    for sub in agent.root_agent.sub_agents:
        assert sub.model.model == "gemini-3.5-flash-lite"
    assert agent.lookup_agent.tools == [
        agent.search_drug_labels,
        agent.search_recalls,
        agent.search_shortages,
    ]
    assert agent.answer_agent.tools == [agent.save_pharmacist_request_tool]
    assert agent.save_pharmacist_request_tool._require_confirmation is True
    assert agent.lookup_agent.output_schema is agent.LookupResult
    assert agent.lookup_agent.output_key == "lookup_result"


def test_lookup_result_schema_validates_label_and_sql_facts():
    res = agent.LookupResult(
        lookup_type="recall",
        coverage="covered",
        drug_name="Niacin",
        facts=[
            agent.DrugFact(
                statement="Class II ongoing recall.",
                drug_name="Niacin",
                source_id="D-0587-2026",
                match_type="exact_product",
                date="2026-06-17",
            )
        ],
        note="FDA does not update recall status after classifying it.",
    )
    assert res.lookup_type == "recall"
    assert res.facts[0].match_type == "exact_product"
    assert res.facts[0].passage is None


def test_recall_and_shortage_tools_call_db(monkeypatch):
    class DummyConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(agent.db, "connect", lambda: DummyConn())
    monkeypatch.setattr(agent.db, "find_recalls", lambda conn, name: [{"recall_number": "D-1"}])
    monkeypatch.setattr(agent.db, "find_shortages", lambda conn, name: [{"status": "Current"}])

    recalls = agent.search_recalls("Exampledrug")
    assert recalls["recalls"] == [{"recall_number": "D-1"}]
    assert "report_date" in recalls["note"]

    shortages = agent.search_shortages("Exampledrug")
    assert shortages == {"shortages": [{"status": "Current"}]}


def test_save_pharmacist_request_uses_handoff_connection(monkeypatch):
    class DummyConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(agent.db, "connect_handoff", lambda: DummyConn())
    monkeypatch.setattr(
        agent.db,
        "insert_pharmacist_request",
        lambda conn, **kw: 42 if kw["drug_name"] == "Pradaxa" else 0,
    )
    assert agent.save_pharmacist_request(
        drug_name="Pradaxa",
        question="Can they take ibuprofen?",
        summary="NSAIDs increase bleeding risk.",
        sources="(Pradaxa, passage 16)",
    ) == {"saved": True, "request_id": 42, "drug_name": "Pradaxa"}
