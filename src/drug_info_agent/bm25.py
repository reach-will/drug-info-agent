"""BM25 search over passages, using bm25s.

Settings (English stemming and stopwords) are the ones that reproduce the
FDARxBench paper's BM25 scores; the paper doesn't state them.
"""

from __future__ import annotations

from collections.abc import Sequence

import bm25s
import Stemmer

_STEMMER = Stemmer.Stemmer("english")


def _tokenize(texts: Sequence[str]):
    return bm25s.tokenize(
        list(texts), stopwords="en", stemmer=_STEMMER, show_progress=False
    )


class BM25Index:
    def __init__(self, passages: Sequence[str]):
        self._size = len(passages)
        self._retriever = bm25s.BM25()
        self._retriever.index(_tokenize(passages), show_progress=False)

    def search(
        self, queries: Sequence[str], k: int
    ) -> list[list[tuple[int, float]]]:
        """Return the top k (passage number, score) pairs for each query."""
        k = min(k, self._size)
        docs, scores = self._retriever.retrieve(
            _tokenize(queries), k=k, show_progress=False
        )
        return [
            [(int(d), float(s)) for d, s in zip(row_docs, row_scores)]
            for row_docs, row_scores in zip(docs, scores)
        ]
