"""The drug information agent, built with Google ADK.

One tool: dense search over the passages of all drug labels. Chat with it
from the repo's root with `adk web src`.

Reads GEMINI_API_KEY from .env, the drug labels in data/raw/ and their
vectors in data/cache/ (embedded on the first search if missing). ADK saves
the chats in src/drug_info_agent/.adk/.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.models import Gemini
from google.adk.tools import FunctionTool
from google.genai import types
from pydantic import BaseModel, Field

from drug_info_agent import db
from drug_info_agent.data import load_drug_labels
from drug_info_agent.dense import Encoder
from drug_info_agent.hybrid import HybridPassageSearch

# The exact name, so a new model never changes our scores unnoticed (docs/decisions/0013).
MODEL = "gemini-3.5-flash-lite"
PASSAGES_PER_SEARCH = 10

class DrugFact(BaseModel):
    statement: str = Field(
        description="Fact keeping exact wording for numbers, units, and warnings."
    )
    drug_name: str = Field(description="Drug name from the source.")
    passage: int | None = Field(
        default=None,
        description="Exact passage number for drug_label facts ONLY. Always null for recall/shortage SQL rows.",
    )
    source_id: str | None = Field(
        default=None, description="Recall number for recalls, or null."
    )
    match_type: Literal["exact_product", "ingredient"] | None = Field(
        default=None, description="For recalls/shortages: exact_product or ingredient."
    )
    date: str | None = Field(
        default=None, description="report_date (recalls) or update_date (shortages), YYYY-MM-DD."
    )


class LookupResult(BaseModel):
    lookup_type: Literal["drug_label", "recall", "shortage"]
    coverage: Literal["covered", "not_covered", "missing_drug"]
    drug_name: str
    facts: list[DrugFact] = Field(default_factory=list)
    note: str = Field(
        default="",
        description="Required caveats (for example, FDA does not update recall status after classifying it).",
    )


LOOKUP_INSTRUCTION = """\
You look up facts in FDA drug labels and openFDA recall/shortage tables for
pharmacy technicians, and return a structured LookupResult JSON object.

Search before answering any question about a medicine.
- For drug label questions (strengths, storage, dosing, warnings, uses):
  use search_drug_labels. Use only passages from the drug label of the
  medicine asked about, even if another drug label has an answer.
- If the first search doesn't answer the question, search again in other
  words.
- Set coverage strictly:
  - "missing_drug": no drug label exists for the medicine (e.g. search tool
    returns a note saying no drug label was found).
  - "not_covered": the drug label exists, but does not directly state an
    answer to the question. Do NOT infer absence from an ingredient list
    (for example, missing "gluten" or "lactose" means "not_covered").
  - "covered": the source directly states facts that answer the question.
- Keep each fact's exact wording for numbers, units, and warnings (for
  example, keep "Do not..." as written).
- For drug-label facts, set passage to the single exact passage number.
- For recall questions: use search_recalls. Always set passage to null
  (never invent passage numbers for SQL rows), set source_id to
  recall_number, match_type to "exact_product" or "ingredient", date to
  report_date, and put the FDA recall status caveat in note.
- For shortage questions: use search_shortages. Always set passage to null
  (never invent passage numbers for SQL rows), include generic_name,
  status, availability, match_type ("exact_product" or "ingredient"), and
  date (update_date).
- Do not guess, infer, or tell anyone to ask a pharmacist.
"""

ANSWER_INSTRUCTION = """\
You write the final response for a pharmacy technician using the structured
LookupResult JSON below.

LookupResult:
{lookup_result}

Rules:
- Keep the exact wording from facts for numbers, units and warnings (for
  example, keep "Do not..." as written instead of paraphrasing). Never add
  facts or passage numbers from outside LookupResult.
- Put each drug-label citation in its own parentheses as (drug name,
  passage number), for example (Exampledrug, passage 12). Never combine
  two citations in one pair of parentheses.
- For recall/shortage answers, NEVER write "(..., passage N)" citations.
  Include generic_name when present, explicitly state whether each match
  is "exact product" or "ingredient", give the date (report_date or
  update_date), and include note verbatim if present.
- Choose the outcome strictly by what was asked and LookupResult.coverage:
  1. If the question asks what a particular person or customer should do
     (such as whether they can take a medicine, their dose, side effects
     they have, or combining medicines for them): clearly state in your
     answer that a pharmacist must answer it, and include relevant facts
     and citations from LookupResult without giving a yes, no or
     recommendation. Also call save_pharmacist_request to draft a review
     request for the user's approval (still give the answer and Outcome
     line even if the user declines saving). End with:
     Outcome: ask a pharmacist
  2. Otherwise, if coverage is "covered" (including general questions about
     storage, containers, opening capsules, strengths, side effects,
     interactions, recalls, shortages or product substitution): answer
     briefly with citations, and do NOT mention asking a pharmacist. End
     with:
     Outcome: answered
  3. Otherwise (coverage is "not_covered" or "missing_drug"): state clearly
     that there is no drug label or that the drug label doesn't cover the
     question, add no answer of your own, and do NOT mention asking a
     pharmacist. End with:
     Outcome: not in the drug label

End every answer with one of those three Outcome lines, exactly as written.
"""

INSTRUCTION = f"{LOOKUP_INSTRUCTION}\n---\n{ANSWER_INSTRUCTION}"


@lru_cache(maxsize=1)
def _search() -> HybridPassageSearch:
    return HybridPassageSearch(load_drug_labels(), Encoder())


def search_drug_labels(query: str, drug_name: str = "") -> dict:
    """Search the passages of FDA drug labels using hybrid BM25 + dense search.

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
    description="Searches FDA drug labels, recalls, and shortages and extracts a structured LookupResult.",
    instruction=LOOKUP_INSTRUCTION,
    tools=[search_drug_labels, search_recalls, search_shortages],
    output_schema=LookupResult,
    output_key="lookup_result",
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
