"""Score BM25 over all drug labels, with and without a drug-name filter.

Usage: python scripts/eval_across_labels.py
Writes results/across_labels_bm25.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from drug_label_assistant import data
from drug_label_assistant.across_labels import (
    DrugNameMatcher,
    score_both,
    search_all,
    search_named_drugs,
)
from drug_label_assistant.within_label import METRICS

OUT = Path(__file__).resolve().parents[1] / "results" / "across_labels_bm25.json"

RETRIEVERS = {
    "bm25_all_labels": search_all,
    "bm25_named_drugs_first": search_named_drugs,
}


def main() -> None:
    drug_labels = data.load_drug_labels()
    questions = [q for q in data.load_questions() if q.gold]
    match = DrugNameMatcher(drug_labels)
    names_own = {q.qid: q.set_id in match(q.text) for q in questions}
    subsets = {
        "all": questions,
        "names_its_drug": [q for q in questions if names_own[q.qid]],
        "does_not_name_its_drug": [q for q in questions if not names_own[q.qid]],
    }

    results = {}
    for name, search in RETRIEVERS.items():
        run = search(drug_labels, questions)
        results[name] = {
            subset: score_both(qs, run) for subset, qs in subsets.items()
        }

    for subset in subsets:
        print(f"\n{subset} ({len(subsets[subset])} questions)")
        print(f"{'retriever':24}{'level':9}{'task':10}"
              + "".join(f"{m:>11}" for m in METRICS))
        for name in RETRIEVERS:
            for level, by_task in results[name][subset].items():
                for task, row in by_task.items():
                    print(f"{name:24}{level:9}{task:10}"
                          + "".join(f"{row[m]:>11.3f}" for m in METRICS))

    counts = {
        subset: {t: sum(q.task == t for q in qs) for t in ("factual", "multihop")}
        for subset, qs in subsets.items()
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(
        json.dumps(
            {"scope": "across_labels", "questions": counts, "scores": results},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
