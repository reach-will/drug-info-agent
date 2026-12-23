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
    assert agent.answer_agent.tools == []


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
