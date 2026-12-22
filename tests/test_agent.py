from drug_info_agent import agent
from drug_info_agent.data import DrugLabel

LABEL = DrugLabel("set-1", "Exampledrug", ("Store cold.", "Take with food."))


def test_search_tool_returns_what_a_source_needs(monkeypatch):
    calls = []

    def search(query, k):
        calls.append((query, k))
        return [(LABEL, 1)]

    monkeypatch.setattr(agent, "_search", lambda: search)
    assert agent.search_drug_labels("Exampledrug food") == {
        "passages": [
            {
                "drug_name": "Exampledrug",
                "set_id": "set-1",
                "passage": 1,
                "text": "Take with food.",
            }
        ]
    }
    assert calls == [("Exampledrug food", agent.PASSAGES_PER_SEARCH)]


def test_agent_uses_the_chosen_model_and_only_the_search_tool():
    assert agent.root_agent.model.model == "gemini-3.5-flash-lite"
    assert agent.root_agent.tools == [agent.search_drug_labels]
