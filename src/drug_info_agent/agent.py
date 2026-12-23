"""The drug information agent, built with Google ADK.

One tool: dense search over the passages of all drug labels. Chat with it
from the repo's root with `adk web src`.

Reads GEMINI_API_KEY from .env, the drug labels in data/raw/ and their
vectors in data/cache/ (embedded on the first search if missing). ADK saves
the chats in src/drug_info_agent/.adk/.
"""

from __future__ import annotations

from functools import lru_cache

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.models import Gemini
from google.adk.tools import FunctionTool
from google.genai import types

from drug_info_agent import db
from drug_info_agent.data import load_drug_labels
from drug_info_agent.dense import Encoder, PassageSearch

# The exact name, so a new model never changes our scores unnoticed (docs/decisions/0013).
MODEL = "gemini-3.5-flash-lite"
PASSAGES_PER_SEARCH = 10

LOOKUP_INSTRUCTION = """\
You look up facts in FDA drug labels and openFDA recall/shortage tables for
pharmacy technicians.

Search before answering any question about a medicine.
- For drug label questions (strengths, storage, dosing, warnings, uses):
  use search_drug_labels. Use only passages from the drug label of the
  medicine asked about, even if another drug label has an answer.
- If the first search doesn't answer the question, search again in other
  words.
- Report only what the retrieved passages say, keeping the drug label's own
  wording for numbers, units and warnings.
- After each drug-label fact, cite the exact single passage number as
  (drug name, passage number), for example (Exampledrug, passage 12).
- If there is no drug label for the medicine, or its drug label doesn't
  cover the question, state that clearly and stop. Do not guess, infer,
  or tell anyone to ask a pharmacist.
- For recall questions: use search_recalls. State whether each match is
  an exact product match or an ingredient match, give the report_date,
  classification, status and recall_number, and note that the FDA does
  not update a recall's status after classifying it (check the FDA for
  current status).
- For shortage questions: use search_shortages. State whether each match
  is an exact product match or an ingredient match, and give the status,
  availability and update_date.
"""

ANSWER_INSTRUCTION = """\
You write the final response for a pharmacy technician using the lookup
notes below.

Lookup notes:
{lookup_notes}

Rules:
- Keep the exact wording from the lookup notes for numbers, units and
  warnings (for example, keep "Do not..." as written instead of
  paraphrasing). Never add facts or passage numbers from outside them.
- Put each citation in its own parentheses as (drug name, passage number),
  for example (Exampledrug, passage 12). Never combine two citations in
  one pair of parentheses.
- Choose the outcome strictly by what was asked:
  1. If the question asks what a particular person or customer should do
     (such as whether they can take a medicine, their dose, side effects
     they have, or combining medicines for them): clearly state in your
     answer that a pharmacist must answer it, and include relevant facts
     and citations from the lookup notes without giving a yes, no or
     recommendation. Also call save_pharmacist_request to draft a review
     request for the user's approval (still give the answer and Outcome
     line even if the user declines saving). End with:
     Outcome: ask a pharmacist
  2. Otherwise, if the lookup notes state an answer from the drug label
     (including general questions about storage, containers, opening
     capsules, strengths or product substitution): answer briefly with the
     citations, and do NOT mention asking a pharmacist. End with:
     Outcome: answered
  3. Otherwise (no drug label for the medicine, or the drug label doesn't
     cover the question): state that clearly, and do NOT mention asking a
     pharmacist. End with:
     Outcome: not in the drug label

End every answer with one of those three Outcome lines, exactly as written.
"""

INSTRUCTION = f"{LOOKUP_INSTRUCTION}\n---\n{ANSWER_INSTRUCTION}"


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


def search_recalls(drug_name: str) -> dict:
    """Search openFDA drug recalls by product or ingredient name.

    Args:
        drug_name: Medicine or ingredient name to look up, such as "Propranolol".
    """
    with db.connect() as conn:
        recalls = db.find_recalls(conn, drug_name)
    return {
        "recalls": recalls,
        "note": (
            "FDA does not update a recall's status after classifying it; "
            "always give the report_date and point to the FDA for current status."
        ),
    }


def search_shortages(drug_name: str) -> dict:
    """Search openFDA drug shortages by product or ingredient name.

    Args:
        drug_name: Medicine or ingredient name to look up, such as "Methylphenidate".
    """
    with db.connect() as conn:
        shortages = db.find_shortages(conn, drug_name)
    return {"shortages": shortages}


def save_pharmacist_request(
    drug_name: str, question: str, summary: str, sources: str = ""
) -> dict:
    """Draft and save a pharmacist review request after user approval.

    Args:
        drug_name: Medicine name the question is about.
        question: The customer's or technician's clinical question.
        summary: Short summary of the situation and relevant label facts.
        sources: Citations such as "(Pradaxa, passage 16)".
    """
    with db.connect_handoff() as conn:
        request_id = db.insert_pharmacist_request(
            conn,
            drug_name=drug_name,
            question=question,
            summary=summary,
            sources=sources,
        )
    return {"saved": True, "request_id": request_id, "drug_name": drug_name}


save_pharmacist_request_tool = FunctionTool(
    save_pharmacist_request, require_confirmation=True
)


# Google sometimes answers 503 (busy). Without retries that ends the chat.
_MODEL = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=5))

lookup_agent = LlmAgent(
    name="lookup_agent",
    model=_MODEL,
    description="Searches FDA drug labels, recalls, and shortages and extracts grounded facts.",
    instruction=LOOKUP_INSTRUCTION,
    tools=[search_drug_labels, search_recalls, search_shortages],
    output_key="lookup_notes",
)

answer_agent = LlmAgent(
    name="answer_agent",
    model=_MODEL,
    description="Classifies the outcome, drafts pharmacist requests, and formats the final response.",
    instruction=ANSWER_INSTRUCTION,
    tools=[save_pharmacist_request_tool],
)

root_agent = SequentialAgent(
    name="drug_info_agent",
    description="Answers questions from FDA drug labels and shows the source.",
    sub_agents=[lookup_agent, answer_agent],
)
