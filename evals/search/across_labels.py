"""Score search over all drug labels, with and without a drug-name filter.

Usage: python evals/search/across_labels.py
Writes evals/search/results/across_labels.json, and caches the embeddings in
data/cache/embeddings/ so later runs skip the model.
"""

from __future__ import annotations

import json
from pathlib import Path

from drug_info_agent import data
from drug_info_agent.across_labels import (
    METRICS,
    DrugNameMatcher,
    score_both,
    search_all,
    search_named_drugs,
)
from drug_info_agent.dense import DenseSearch, Encoder
from drug_info_agent.hybrid import fuse_runs

OUT = Path(__file__).resolve().parent / "results" / "across_labels.json"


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

    encoder = Encoder()
    dense_model = encoder.model_name
    dense = DenseSearch(drug_labels, questions, encoder)
    bm25_all = search_all(drug_labels, questions)
    bm25_named = search_named_drugs(drug_labels, questions)
    dense_all = search_all(drug_labels, questions, search=dense)
    dense_named = search_named_drugs(drug_labels, questions, search=dense)

    runs = {
        "bm25_all_labels": bm25_all,
        "bm25_named_drugs_first": bm25_named,
        "dense_all_labels": dense_all,
        "dense_named_drugs_first": dense_named,
        "hybrid_all_labels": fuse_runs([bm25_all, dense_all]),
        "hybrid_named_drugs_first": fuse_runs([bm25_named, dense_named]),
    }

    results = {}
    for name, run in runs.items():
        results[name] = {
            subset: score_both(qs, run) for subset, qs in subsets.items()
        }

    for subset in subsets:
        print(f"\n{subset} ({len(subsets[subset])} questions)")
        print(f"{'retriever':26}{'level':9}{'task':10}"
              + "".join(f"{m:>11}" for m in METRICS))
        for name in runs:
            for level, by_task in results[name][subset].items():
                for task, row in by_task.items():
                    print(f"{name:26}{level:9}{task:10}"
                          + "".join(f"{row[m]:>11.3f}" for m in METRICS))

    counts = {
        subset: {t: sum(q.task == t for q in qs) for t in ("factual", "multihop")}
        for subset, qs in subsets.items()
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(
        json.dumps(
            {"scope": "across_labels", "dense_model": dense_model,
             "questions": counts, "scores": results},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
