"""Load FDARxBench drug labels and questions."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "fdarxbench"
DRUG_LABELS_PATH = RAW_DIR / "labels.jsonl"
QUESTIONS_PATH = RAW_DIR / "qa.jsonl"


@dataclass(frozen=True)
class DrugLabel:
    set_id: str
    drug_name: str
    passages: tuple[str, ...]


@dataclass(frozen=True)
class Question:
    qid: str
    task: str  # "factual", "multihop" or "refusal"
    set_id: str
    text: str
    gold: tuple[int, ...]  # passage numbers inside the question's label
    gold_texts: tuple[str, ...]  # passage text as quoted by the benchmark


def read_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def load_drug_labels(path: Path = DRUG_LABELS_PATH) -> dict[str, DrugLabel]:
    """Return drug labels by set_id, skipping records with no id or no passages."""
    drug_labels = {}
    for rec in read_jsonl(path):
        if rec["set_id"] and rec["chunks"]:
            drug_labels[rec["set_id"]] = DrugLabel(
                rec["set_id"], rec["drug_name"], tuple(rec["chunks"])
            )
    return drug_labels


def load_questions(path: Path = QUESTIONS_PATH) -> list[Question]:
    questions = []
    for rec in read_jsonl(path):
        gold, gold_texts = [], []
        for ctx in rec["context"]:
            if ctx["doc_chunk_index"] not in gold:
                gold.append(ctx["doc_chunk_index"])
                gold_texts.append(ctx["text"])
        questions.append(
            Question(
                rec["qid"],
                rec["task"],
                rec["set_id"],
                rec["question"],
                tuple(gold),
                tuple(gold_texts),
            )
        )
    return questions
