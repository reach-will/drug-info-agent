"""Dense (embedding) search with sentence-transformers and numpy.

Passages and test questions are embedded once and cached in data/cache/, so
later runs skip the model. The agent's searches aren't cached. Vectors are normalized, so a dot product is
cosine similarity.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from drug_info_agent.across_labels import Run, passage_id
from drug_info_agent.data import DrugLabel, Question

CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "cache" / "embeddings"

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
# bge models expect this prefix on queries, not on passages.
BGE_QUERY_PROMPT = "Represent this sentence for searching relevant passages: "


class Encoder:
    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        query_prompt: str = BGE_QUERY_PROMPT,
        cache_dir: Path = CACHE_DIR,
        batch_size: int = 64,
    ):
        self.model_name = model_name
        self.query_prompt = query_prompt
        self.cache_dir = cache_dir
        self.batch_size = batch_size
        self._model = None

    def passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, prompt="")

    def queries(self, texts: Sequence[str], cache: bool = True) -> np.ndarray:
        return self._encode(texts, prompt=self.query_prompt, cache=cache)

    def _encode(self, texts: Sequence[str], prompt: str, cache: bool = True) -> np.ndarray:
        digest = hashlib.sha256(
            "\0".join([self.model_name, prompt, *texts]).encode("utf-8")
        ).hexdigest()[:16]
        path = self.cache_dir / f"{self.model_name.replace('/', '__')}-{digest}.npy"
        if cache and path.exists():
            return np.load(path)
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        vectors = self._model.encode(
            list(texts),
            prompt=prompt or None,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 1000,
        ).astype(np.float32)
        if cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            np.save(path, vectors)
        return vectors


def top_k(
    queries: np.ndarray, passages: np.ndarray, k: int, batch: int = 1024
) -> list[list[tuple[int, float]]]:
    """Top k (passage row, score) pairs per query, by dot product."""
    k = min(k, len(passages))
    results = []
    for start in range(0, len(queries), batch):
        scores = queries[start : start + batch] @ passages.T
        best = np.argpartition(-scores, k - 1, axis=1)[:, :k]
        for row_scores, row_best in zip(scores, best):
            order = row_best[np.argsort(-row_scores[row_best])]
            results.append([(int(i), float(row_scores[i])) for i in order])
    return results


class PassageSearch:
    """Search every passage of the given drug labels with one new query."""

    def __init__(self, drug_labels: dict[str, DrugLabel], encoder: Encoder):
        self._encoder = encoder
        self._drug_labels = drug_labels
        self._passages: list[tuple[DrugLabel, int]] = []
        self._rows: dict[str, np.ndarray] = {}
        for set_id, label in drug_labels.items():
            start = len(self._passages)
            for n in range(len(label.passages)):
                self._passages.append((label, n))
            self._rows[set_id] = np.arange(start, len(self._passages))
        self._vectors = encoder.passages([label.passages[n] for label, n in self._passages])

    def _matching_rows(self, drug_name: str) -> np.ndarray | None:
        target = drug_name.strip().lower()
        if not target:
            return None
        matched = [
            self._rows[set_id]
            for set_id, label in self._drug_labels.items()
            if len(self._rows[set_id])
            and (
                target in label.drug_name.lower()
                or re.search(rf"(?<!\w){re.escape(label.drug_name.lower())}(?!\w)", target)
            )
        ]
        return np.concatenate(matched) if matched else np.array([], dtype=np.intp)

    def __call__(
        self, query: str, k: int, drug_name: str = ""
    ) -> list[tuple[DrugLabel, int]]:
        """The k closest (drug label, passage number) pairs, best first."""
        rows = self._matching_rows(drug_name)
        if rows is not None and len(rows) == 0:
            return []
        vectors = self._vectors if rows is None else self._vectors[rows]
        [hits] = top_k(self._encoder.queries([query], cache=False), vectors, k)
        if rows is None:
            return [self._passages[row] for row, _ in hits]
        return [self._passages[int(rows[row])] for row, _ in hits]


class DenseSearch:
    """A search function (see across_labels.Search) over precomputed vectors.

    Embeds every passage and every given question up front; each call then
    ranks only the passages of the drug labels it's given.
    """

    def __init__(
        self,
        drug_labels: dict[str, DrugLabel],
        questions: list[Question],
        encoder: Encoder,
    ):
        self._ids, texts, self._rows = [], [], {}
        for set_id, label in drug_labels.items():
            start = len(self._ids)
            for n, text in enumerate(label.passages):
                self._ids.append(passage_id(set_id, n))
                texts.append(text)
            self._rows[set_id] = np.arange(start, len(self._ids))
        self._vectors = encoder.passages(texts)
        query_vectors = encoder.queries([q.text for q in questions])
        self._query_vectors = dict(zip((q.qid for q in questions), query_vectors))

    def __call__(
        self,
        drug_labels: dict[str, DrugLabel],
        set_ids: list[str],
        questions: list[Question],
        k: int,
    ) -> Run:
        rows = np.concatenate([self._rows[s] for s in set_ids])
        queries = np.stack([self._query_vectors[q.qid] for q in questions])
        results = top_k(queries, self._vectors[rows], k)
        return {
            q.qid: {self._ids[rows[i]]: score for i, score in hits}
            for q, hits in zip(questions, results)
        }
