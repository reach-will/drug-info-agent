"""Hybrid retrieval combining BM25 and dense search via Reciprocal Rank Fusion (RRF).

RRF score for an item across ranked lists is:

    sum(1 / (k + rank))   where rank is 1-indexed (default k=60).

No score normalization is needed because RRF depends only on rank order.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from drug_info_agent.across_labels import Run
from drug_info_agent.bm25 import BM25Index
from drug_info_agent.data import DrugLabel
from drug_info_agent.dense import Encoder, PassageSearch

RRF_K = 60


def rrf_fuse(
    rankings: Sequence[Sequence[str]], *, k: int = RRF_K, top_n: int | None = None
) -> list[tuple[str, float]]:
    """Fuse multiple ordered id lists with Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    fused = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return fused[:top_n] if top_n is not None else fused


def fuse_runs(runs: Sequence[Run], *, k: int = RRF_K, top_n: int = 100) -> Run:
    """Fuse multiple offline Run dicts ({qid: {pid: score}}) with RRF."""
    qids = sorted({qid for run in runs for qid in run})
    fused: Run = {}
    for qid in qids:
        rankings = [
            [pid for pid, _ in sorted(run[qid].items(), key=lambda p: -p[1])]
            for run in runs
            if qid in run
        ]
        fused[qid] = dict(rrf_fuse(rankings, k=k, top_n=top_n))
    return fused


def _matching_set_ids(
    drug_labels: dict[str, DrugLabel], drug_name: str
) -> list[str] | None:
    target = drug_name.strip().lower()
    if not target:
        return None
    return [
        set_id
        for set_id, label in drug_labels.items()
        if target in label.drug_name.lower()
        or re.search(rf"(?<!\w){re.escape(label.drug_name.lower())}(?!\w)", target)
    ]


class HybridPassageSearch:
    """Runtime BM25 + dense search fused with RRF, with optional drug_name filter."""

    def __init__(
        self,
        drug_labels: dict[str, DrugLabel],
        encoder: Encoder,
        *,
        rrf_k: int = RRF_K,
        candidates: int = 50,
    ):
        self._drug_labels = drug_labels
        self._dense = PassageSearch(drug_labels, encoder)
        self._rrf_k = rrf_k
        self._candidates = candidates
        self._passages = [
            (label, n) for label in drug_labels.values() for n in range(len(label.passages))
        ]
        self._by_key = {f"{label.set_id}:{n}": (label, n) for label, n in self._passages}
        self._bm25 = BM25Index([label.passages[n] for label, n in self._passages])
        self._per_label_bm25: dict[str, BM25Index] = {}

    def _bm25_hits(self, query: str, matched: list[str] | None, n: int) -> list[str]:
        if matched is None:
            [hits] = self._bm25.search([query], k=n)
            return [f"{self._passages[idx][0].set_id}:{self._passages[idx][1]}" for idx, _ in hits]
        if not matched:
            return []
        key = ",".join(sorted(matched))
        if key not in self._per_label_bm25:
            texts = [
                self._drug_labels[sid].passages[p]
                for sid in matched
                for p in range(len(self._drug_labels[sid].passages))
            ]
            self._per_label_bm25[key] = BM25Index(texts)
        mapping = [
            f"{sid}:{p}"
            for sid in matched
            for p in range(len(self._drug_labels[sid].passages))
        ]
        [hits] = self._per_label_bm25[key].search([query], k=n)
        return [mapping[idx] for idx, _ in hits]

    def __call__(
        self, query: str, k: int, drug_name: str = ""
    ) -> list[tuple[DrugLabel, int]]:
        matched = _matching_set_ids(self._drug_labels, drug_name)
        if matched is not None and len(matched) == 0:
            return []
        pool = max(k, self._candidates)
        dense_hits = [
            f"{label.set_id}:{n}"
            for label, n in self._dense(query, k=pool, drug_name=drug_name)
        ]
        bm25_hits = self._bm25_hits(query, matched, pool)
        fused = rrf_fuse([bm25_hits, dense_hits], k=self._rrf_k, top_n=k)
        return [self._by_key[pid] for pid, _ in fused]
