"""Score BM25 inside each question's own label and compare with the paper.

Recall@k is compared with the paper. Hit rate and MRR are added so this
setting can be compared with the search across all drug labels.

Usage: python scripts/eval_within_label.py
Writes results/within_label_bm25.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from drug_info_agent import data
from drug_info_agent.across_labels import METRICS as HIT_RATE_MRR
from drug_info_agent.within_label import (
    METRICS,
    PAPER_BM25,
    score_by_task,
    search_within_label,
)

OUT = Path(__file__).resolve().parents[1] / "results" / "within_label_bm25.json"


def main() -> None:
    drug_labels = data.load_drug_labels()
    questions = [q for q in data.load_questions() if q.gold]
    run = search_within_label(drug_labels, questions)
    scores = score_by_task(questions, run)
    hit_rate_mrr = score_by_task(questions, run, metrics=HIT_RATE_MRR)

    print(f"{'task':10}" + "".join(f"{m:>22}" for m in METRICS))
    for task, row in scores.items():
        cells = "".join(
            f"{row[m]:>10.3f} (paper {PAPER_BM25[task][m]:.3f})" for m in METRICS
        )
        print(f"{task:10}{cells}")

    counts = {t: sum(q.task == t for q in questions) for t in scores}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(
        json.dumps(
            {"retriever": "bm25", "scope": "within_label", "questions": counts,
             "scores": scores, "paper": PAPER_BM25,
             "hit_rate_mrr": hit_rate_mrr},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
