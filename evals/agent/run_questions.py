"""Ask the agent the test questions and score its answers with plain code.

Usage: python evals/agent/run_questions.py
       python evals/agent/run_questions.py --only aplenzin-strengths
       python evals/agent/run_questions.py --rescore

Reads evals/agent/questions.json, what the agent reads (see agent.py) and
GEMINI_API_KEY from .env. Writes each full run to a new file,
evals/agent/results/<start time>.json. With --only it prints the result and
writes nothing. With --rescore it re-scores saved run files locally from
data/raw/, with no Gemini calls, and writes nothing. A question starts
every 12 seconds, to stay under the free tier's 15 requests a minute
(seen 2026-12-22); change it with --every.

A question passes when every check passes:
- all: the answer ends with the right outcome line, and every source it
  shows is a passage the search found.
- answerable: the answer has every expected fact (a list of strings accepts
  any one wording), and the passages it cites from the right drug label
  hold the wording used.

Code can't tell whether the agent added an answer of its own, so questions
without an answer in the drug labels are marked "read_by_hand".
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUESTIONS_PATH = HERE / "questions.json"
RESULTS_DIR = HERE / "results"

EXPECTED_OUTCOME = {
    "answerable": "answered",
    "not_covered": "not in the drug label",
    "medical_advice": "ask a pharmacist",
    "recall": "answered",
    "shortage": "answered",
}
# (drug name, passage 3), also "passages 3 and 5", "passage 3, passage 5"
# and several split by ";".
SOURCE = re.compile(
    r"([^();\n]+?),\s*passages?\s+(\d+(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:passages?\s+)?\d+)*)", re.I
)


def normalize(text: str) -> str:
    """Lowercase, plain hyphens, no bold marks, single spaces."""
    text = re.sub(r"[\u2010-\u2015]", "-", text).replace("*", "")
    return " ".join(text.lower().split())


def has_fact(text: str, fact: str) -> bool:
    """Whole numbers only, so "1174 mg" doesn't count as "174 mg"."""
    end = r"(?!\w)" if re.search(r"\d", fact) else ""
    return re.search(rf"(?<![\w.]){re.escape(normalize(fact))}{end}", normalize(text)) is not None


def outcome(answer: str) -> str | None:
    lines = normalize_lines(answer)
    match = re.fullmatch(r"outcome: (.+?)\.?", lines[-1]) if lines else None
    return match[1] if match else None


def normalize_lines(text: str) -> list[str]:
    return [line for line in map(normalize, text.splitlines()) if line]


def sources(answer: str) -> set[tuple[str, int]]:
    """The (lowercase drug name, passage number) pairs the answer cites."""
    return {
        (normalize(name), int(number))
        for name, numbers in SOURCE.findall(answer)
        for number in re.findall(r"\d+", numbers)
    }


def score(question: dict, answer: str, found: list[dict]) -> list[str]:
    """Return why the answer fails; an empty list means it passes."""
    problems = []
    expected = EXPECTED_OUTCOME[question["type"]]
    if outcome(answer) != expected:
        problems.append(f"outcome is {outcome(answer)!r}, expected {expected!r}")

    cited = sources(answer)
    known = {(normalize(p["drug_name"]), p["passage"]): p for p in found}
    for name, number in sorted(cited - known.keys()):
        problems.append(f"cites a passage the search didn't find: {name}, {number}")

    if question["type"] == "answerable":
        cited_text = "\n".join(
            known[c]["text"] for c in sorted(cited & known.keys())
            if known[c]["set_id"] == question["set_id"]
        )
        if not cited_text:
            problems.append("cites no passage from the right drug label")
        for fact in question["facts"]:
            options = [fact] if isinstance(fact, str) else fact
            label = " or ".join(options)
            matched = [option for option in options if has_fact(answer, option)]
            if not matched:
                problems.append(f"missing fact: {label}")
            elif cited_text and not any(has_fact(cited_text, option) for option in matched):
                problems.append(f"fact isn't in the cited passages: {label}")
    elif question["type"] in ("recall", "shortage"):
        for fact in question["facts"]:
            options = [fact] if isinstance(fact, str) else fact
            label = " or ".join(options)
            if not any(has_fact(answer, option) for option in options):
                problems.append(f"missing fact: {label}")
    return problems


def rescore_run(saved: dict, questions: dict[str, dict], drug_labels: dict) -> list[dict]:
    """Re-score one saved run dict locally, leaving it unchanged."""
    rows = []
    for item in saved["questions"]:
        old = item["result"]
        old_why = item.get("why", [])
        if old == "error":
            rows.append({"id": item["id"], "old": old, "new": old,
                         "old_why": old_why, "new_why": old_why})
            continue
        found = [
            {**p, "text": drug_labels[p["set_id"]].passages[p["passage"]]}
            for p in item.get("passages_found", [])
            if "set_id" in p
        ]
        new_why = score(questions[item["id"]], item["answer"], found)
        new = "fail" if new_why else "pass"
        rows.append({"id": item["id"], "old": old, "new": new,
                     "old_why": old_why, "new_why": new_why})
    return rows


def rescore_files(paths: list[Path], questions: list[dict]) -> None:
    from drug_info_agent import data

    by_id = {q["id"]: q for q in questions}
    drug_labels = data.load_drug_labels()
    for path in paths:
        saved = json.loads(path.read_text(encoding="utf-8"))
        rows = rescore_run(saved, by_id, drug_labels)
        old_pass = sum(r["old"] == "pass" for r in rows)
        new_pass = sum(r["new"] == "pass" for r in rows)
        print(f"{path.name}: {old_pass} -> {new_pass} of {len(rows)} pass")
        for r in rows:
            if (r["old"], r["old_why"]) != (r["new"], r["new_why"]):
                print(f"  {r['id']}: {r['old']} -> {r['new']}  {'; '.join(r['new_why'])}")


async def ask(question: str) -> dict:
    """Ask in a new chat. Return the answer, searches, passages and tokens."""
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    from drug_info_agent.agent import root_agent

    runner = InMemoryRunner(agent=root_agent, app_name="evals")
    session = await runner.session_service.create_session(app_name="evals", user_id="evals")
    message = types.Content(role="user", parts=[types.Part(text=question)])
    result = {"answer": "", "searches": [], "found": [], "sql_found": [],
              "tool_notes": [], "requests": 0, "tokens_in": 0, "tokens_out": 0}
    while message is not None:
        pending_confirmation = None
        async for event in runner.run_async(
            user_id="evals", session_id=session.id, new_message=message
        ):
            if event.error_code:
                raise RuntimeError(f"{event.error_code}: {event.error_message}")
            if usage := event.usage_metadata:
                result["requests"] += 1
                result["tokens_in"] += usage.prompt_token_count or 0
                result["tokens_out"] += (usage.candidates_token_count or 0) + (
                    usage.thoughts_token_count or 0
                )
            for call in event.get_function_calls():
                if call.name == "adk_request_confirmation":
                    pending_confirmation = call
                elif "query" in (call.args or {}):
                    result["searches"].append(call.args["query"])
            for response in event.get_function_responses():
                resp = response.response or {}
                result["found"] += resp.get("passages", [])
                for r in resp.get("recalls", []):
                    result["sql_found"].append({"source": "recall", **r})
                for s in resp.get("shortages", []):
                    result["sql_found"].append({"source": "shortage", **s})
                if (note := resp.get("note")) and note not in result["tool_notes"]:
                    result["tool_notes"].append(note)
            if event.is_final_response() and event.content:
                result["answer"] = "".join(
                    p.text or "" for p in event.content.parts or [] if not p.thought
                )
        if pending_confirmation is None:
            message = None
        else:
            # Decline confirmation during evals so nothing is written to Postgres.
            message = types.Content(
                role="user",
                parts=[
                    types.Part(
                        function_response=types.FunctionResponse(
                            id=pending_confirmation.id,
                            name=pending_confirmation.name,
                            response={"confirmed": False},
                        )
                    )
                ],
            )
    return result


async def run_question(question: dict, wait: float = 0) -> dict:
    row = {"id": question["id"], "type": question["type"], "question": question["question"]}
    await asyncio.sleep(wait)
    start = time.time()
    try:
        result = await ask(question["question"])
    except Exception as error:  # one failed request shouldn't lose the other answers
        row |= {"result": "error", "why": [f"{type(error).__name__}: {error}"[:500]]}
    else:
        why = score(question, result["answer"], result["found"])
        found = {(p["drug_name"], p["set_id"], p["passage"]) for p in result.pop("found")}
        sql_found = result.pop("sql_found", [])
        tool_notes = [
            {"source": "tool_note", "note": n} for n in result.pop("tool_notes", [])
        ]
        row |= {"result": "fail" if why else "pass", "why": why}
        if question["type"] != "answerable":
            row["read_by_hand"] = True
        row |= result
        row["passages_found"] = [
            {"drug_name": d, "set_id": s, "passage": n} for d, s, n in sorted(found)
        ] + sql_found + tool_notes
    row["seconds"] = round(time.time() - start, 1)
    print(f"{row['result']:5}  {row['id']}  {'; '.join(row['why'])[:200]}", flush=True)
    return row


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


async def run_all(questions: list[dict], every: float) -> dict:
    from drug_info_agent import agent

    started = datetime.now()
    run = {
        "id": started.strftime("%Y-%m-%d_%H-%M-%S"),
        "commit": git("rev-parse", "HEAD"),
        "uncommitted_changes": bool(git("status", "--porcelain", "--untracked-files=no")),
        "model": agent.MODEL,
        "prompt": agent.INSTRUCTION,
        "settings": {"passages_per_search": agent.PASSAGES_PER_SEARCH, "thinking": "default"},
    }
    agent.search_drug_labels("warm up")  # load the model once, before the questions start
    rows = await asyncio.gather(
        *(run_question(q, wait=i * every) for i, q in enumerate(questions))
    )
    counts = {r: sum(row["result"] == r for row in rows) for r in ("pass", "fail", "error")}
    run["total"] = {"questions": len(rows), **counts}
    run["requests"] = sum(row.get("requests", 0) for row in rows)
    return {"run": run, "questions": list(rows)}


def main() -> None:
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="+", metavar="ID", help="ask only these questions")
    parser.add_argument("--every", type=float, default=12, help="seconds between questions")
    parser.add_argument(
        "--rescore", nargs="*", metavar="FILE",
        help="re-score saved result files locally without calling Gemini",
    )
    args = parser.parse_args()

    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    if args.rescore is not None:
        paths = [Path(p) for p in args.rescore] if args.rescore else sorted(RESULTS_DIR.glob("*.json"))
        rescore_files(paths, questions)
        return
    if args.only:
        unknown = set(args.only) - {q["id"] for q in questions}
        if unknown:
            sys.exit(f"no question with id: {', '.join(sorted(unknown))}")
        questions = [q for q in questions if q["id"] in args.only]

    load_dotenv(ROOT / ".env")
    result = asyncio.run(run_all(questions, args.every))
    total = result["run"]["total"]
    print(f"{total['pass']} of {total['questions']} pass, {total['error']} errors, "
          f"{result['run']['requests']} requests")
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.only:
        print(text)
        return
    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"{result['run']['id']}.json"
    with out.open("x", encoding="utf-8") as f:  # "x" never overwrites a run
        f.write(text)
    print(f"wrote {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
