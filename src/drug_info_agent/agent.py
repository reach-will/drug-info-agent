"""The drug information agent, built with Google ADK.

One tool: dense search over the passages of all drug labels. Chat with it
from the repo's root with `adk web src`.

Reads GEMINI_API_KEY from .env, the drug labels in data/raw/ and their
vectors in data/cache/ (embedded on the first search if missing). ADK saves
the chats in src/drug_info_agent/.adk/.
"""

from __future__ import annotations

from functools import lru_cache

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.genai import types

from drug_info_agent.data import load_drug_labels
from drug_info_agent.dense import Encoder, PassageSearch

# The exact name, so a new model never changes our scores unnoticed (docs/decisions/0013).
MODEL = "gemini-3.5-flash-lite"
PASSAGES_PER_SEARCH = 10

INSTRUCTION = """\
You help pharmacy technicians find facts in FDA drug labels.

Search before you answer a question about a medicine. Answer only from the
passages the search returns, never from your own knowledge.

- Check the drug name on each passage. Use only passages from the drug label
  of the medicine asked about, even if another drug label has an answer.
- If the first search doesn't answer the question, search again in other
  words.
- Answer briefly, and keep the drug label's own wording for numbers, units
  and warnings.
- After each fact, show its source as (drug name, passage number), for
  example (Exampledrug, passage 12).
- If there is no drug label for the medicine, or its drug label doesn't
  answer the question, say so and stop there. Don't guess or infer an answer.
- If the question needs clinical judgment, such as whether a person can or
  should take a medicine, a dose for them, side effects they have or
  combining medicines, say that a pharmacist must answer it. You may show
  what the drug label says, with its source, but don't give a yes, a no or
  a recommendation.

End every answer with one of these lines, exactly as written:
Outcome: answered
Outcome: not in the drug label
Outcome: ask a pharmacist
Use the second one also when there is no drug label for the medicine.
"""


@lru_cache(maxsize=1)
def _search() -> PassageSearch:
    return PassageSearch(load_drug_labels(), Encoder())


def search_drug_labels(query: str, drug_name: str = "") -> dict:
    """Search the passages of FDA drug labels by meaning.

    Returns the closest passages, best first, even when none of them answers
    the question. Pass drug_name whenever the question names a medicine so
    only that medicine's drug label is searched.

    Args:
        query: What to look for, including the medicine's name, such as
            "Exampledrug storage temperature".
        drug_name: Medicine name to filter by, such as "Exampledrug". Leave
            empty only if the question names no medicine.
    """
    hits = _search()(query, k=PASSAGES_PER_SEARCH, drug_name=drug_name)
    result: dict = {
        "passages": [
            {
                "drug_name": label.drug_name,
                "set_id": label.set_id,
                "passage": n,
                "text": label.passages[n],
            }
            for label, n in hits
        ]
    }
    if drug_name.strip() and not hits:
        result["note"] = f"No drug label found for {drug_name!r}."
    return result


root_agent = LlmAgent(
    name="drug_info_agent",
    # Google sometimes answers 503 (busy). Without retries that ends the chat.
    model=Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=5)),
    description="Answers questions from FDA drug labels and shows the source.",
    instruction=INSTRUCTION,
    tools=[search_drug_labels],
)
