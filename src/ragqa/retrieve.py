"""Retrieval modes compared in the evaluation.

  bm25           keyword search (the baseline)
  dense          FAISS cosine search over bge embeddings
  hybrid         BM25 + dense, merged with reciprocal-rank fusion (RRF)
  dense+rerank   dense top-N, re-scored by a cross-encoder
  hybrid+rerank  hybrid top-N, re-scored by a cross-encoder

Every mode returns the same Hit objects, so the generator and the eval don't care which
one produced them.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import numpy as np

from ragqa.embeddings import Embedder
from ragqa.filters import QueryFilters, latest_fiscal_years, parse_filters
from ragqa.index import Hit, VectorIndex
from ragqa.ingest import Chunk
from ragqa.query import expand, for_company

Mode = Literal["bm25", "dense", "hybrid", "dense+rerank", "hybrid+rerank"]
MODES: tuple[Mode, ...] = ("bm25", "dense", "hybrid", "dense+rerank", "hybrid+rerank")

DEFAULT_RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"

_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "will",
        "with",
        "how",
        "did",
        "does",
        "do",
    ]
)
_TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text: str) -> list[str]:
    """Lowercase word/number tokens; keeps decimals like '16.5' and drops stopwords.

    Numbers matter here (years, quarters, '674'), so no stemming or digit stripping.
    """
    text = text.lower().replace(",", "")  # "2,611" -> "2611" so numbers match either way
    return [t for t in _TOKEN.findall(text) if t not in _STOPWORDS]


class Retriever(ABC):
    @abstractmethod
    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        """Top-k hits; `allowed` is an optional boolean mask over the index's chunks."""


class BM25Retriever(Retriever):
    """Keyword search with bm25s (sparse-matrix BM25; fast enough for 100k+ chunks)."""

    def __init__(self, chunks: Sequence[Chunk], retriever=None) -> None:
        import bm25s

        self.chunks = list(chunks)
        if retriever is None:
            retriever = bm25s.BM25()
            corpus_tokens = [tokenize(c.index_text()) for c in self.chunks]
            retriever.index(corpus_tokens, show_progress=False)
        self._bm25 = retriever

    def save(self, directory: Path) -> None:
        self._bm25.save(str(directory))

    @classmethod
    def load(cls, directory: Path, chunks: Sequence[Chunk]) -> BM25Retriever:
        import bm25s

        return cls(chunks, bm25s.BM25.load(str(directory)))

    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        # Words never seen in the corpus can't match anything; bm25s rejects them.
        vocab = self._bm25.vocab_dict
        tokens = [t for t in tokenize(query) if t in vocab]
        if not tokens:
            return []
        n_allowed = len(self.chunks) if allowed is None else int(allowed.sum())
        k = min(k, n_allowed)
        if k == 0:
            return []
        mask = None if allowed is None else allowed.astype(np.float32)
        ids, scores = self._bm25.retrieve([tokens], k=k, show_progress=False, weight_mask=mask)
        return [
            Hit(self.chunks[int(i)], float(s))
            for i, s in zip(ids[0], scores[0], strict=True)
            if s > 0
        ]


class DenseRetriever(Retriever):
    def __init__(self, index: VectorIndex, embedder: Embedder) -> None:
        self.index = index
        self.embedder = embedder

    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        return self.index.search(self.embedder.embed_query(query), k, allowed)


def rrf_fuse(rankings: Sequence[Sequence[Hit]], k: int, c: int = 60) -> list[Hit]:
    """Reciprocal-rank fusion: score = sum over lists of 1 / (c + rank).

    Uses ranks only, so BM25 scores and cosine similarities never need to be calibrated
    against each other. c=60 is the value from the original RRF paper.
    """
    scores: dict[str, float] = {}
    chunks: dict[str, Chunk] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, 1):
            cid = hit.chunk.chunk_id
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (c + rank)
            chunks[cid] = hit.chunk
    best = sorted(scores, key=lambda cid: (-scores[cid], cid))[:k]
    return [Hit(chunks[cid], scores[cid]) for cid in best]


class HybridRetriever(Retriever):
    def __init__(self, bm25: BM25Retriever, dense: DenseRetriever, depth: int = 50) -> None:
        self.bm25 = bm25
        self.dense = dense
        self.depth = depth

    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        return rrf_fuse(
            [
                self.bm25.retrieve(query, self.depth, allowed),
                self.dense.retrieve(query, self.depth, allowed),
            ],
            k,
        )


class CrossEncoderReranker:
    """Scores (query, chunk) pairs jointly; slower than embeddings but far more precise."""

    def __init__(self, model: str = DEFAULT_RERANKER, model_obj=None) -> None:
        if model_obj is None:
            from sentence_transformers import CrossEncoder

            model_obj = CrossEncoder(model)
        self._model = model_obj
        self.name = model

    def rerank(self, query: str, hits: Sequence[Hit], k: int) -> list[Hit]:
        if not hits:
            return []
        pairs = [(query, h.chunk.index_text()) for h in hits]
        scores = np.asarray(self._model.predict(pairs, batch_size=32), dtype=np.float32)
        order = np.argsort(-scores, kind="stable")[:k]
        return [Hit(hits[i].chunk, float(scores[i])) for i in order]


class RerankRetriever(Retriever):
    def __init__(self, base: Retriever, reranker: CrossEncoderReranker, depth: int = 30) -> None:
        self.base = base
        self.reranker = reranker
        self.depth = depth

    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        return self.reranker.rerank(query, self.base.retrieve(query, self.depth, allowed), k)


class FilteredRetriever(Retriever):
    """Restricts any retriever to chunks matching the company/period named in the query.

    Falls back to the unfiltered search when the question names nothing, or when no chunk
    matches (e.g. a period the corpus doesn't cover), so filtering never empties a result.
    A question naming several companies is searched once per company and the results are
    interleaved, so one company cannot take every slot in a comparison. Queries are
    expanded with the filings' own terms first (see ragqa.query).
    """

    def __init__(self, base: Retriever, chunks: Sequence[Chunk]) -> None:
        self.base = base
        self.chunks = list(chunks)
        self.latest_years = latest_fiscal_years(self.chunks)
        companies = sorted({c.company for c in self.chunks})
        self.by_company = {
            name: np.fromiter((c.company == name for c in self.chunks), bool, len(self.chunks))
            for name in companies
        }
        self.last_filters: QueryFilters | None = None
        # True when the question named a company/period the corpus has nothing for, so the
        # search ran unfiltered: the answer step must be told the passages are off-period.
        self.last_fallback = False

    def retrieve(self, query: str, k: int = 5, allowed: np.ndarray | None = None) -> list[Hit]:
        filters = parse_filters(query)
        self.last_filters = filters
        self.last_fallback = False
        mask = allowed
        if not filters.is_empty():
            fmask = filters.mask(self.chunks, self.latest_years)
            if allowed is not None:
                fmask &= allowed
            if fmask.any():
                mask = fmask
            else:
                self.last_fallback = True
        companies = [c for c in sorted(filters.companies) if c in self.by_company]
        if len(companies) < 2:
            return self.base.retrieve(expand(query), k, mask)

        per_company = []
        share = -(-k // len(companies))  # ceil
        for name in companies:
            cmask = self.by_company[name] if mask is None else mask & self.by_company[name]
            if cmask.any():
                sub = expand(for_company(query, name))
                per_company.append(self.base.retrieve(sub, share, cmask))
        merged: list[Hit] = []
        for rank in range(share):
            merged += [hits[rank] for hits in per_company if rank < len(hits)]
        return merged[:k]


class Retrievers:
    """Builds each retrieval mode on first use and shares the pieces between modes.

    The BM25 index is cached in <index_dir>/bm25/, tagged with the FAISS index's
    created_at so a rebuilt FAISS index never pairs with a stale BM25 index.
    """

    def __init__(
        self,
        index: VectorIndex,
        embedder: Embedder,
        index_dir: Path,
        reranker_model: str = DEFAULT_RERANKER,
        log=lambda msg: None,
    ) -> None:
        self.index = index
        self.embedder = embedder
        self.index_dir = index_dir
        self.reranker_model = reranker_model
        self.log = log
        self._cache: dict[str, object] = {}

    def _bm25(self) -> BM25Retriever:
        if "bm25" not in self._cache:
            directory = self.index_dir / "bm25"
            stamp = directory / "built_for.txt"
            tag = str(self.index.meta.get("created_at", ""))
            if stamp.exists() and stamp.read_text() == tag:
                self._cache["bm25"] = BM25Retriever.load(directory, self.index.chunks)
            else:
                self.log(f"Building BM25 index over {len(self.index.chunks):,} chunks...")
                bm25 = BM25Retriever(self.index.chunks)
                directory.mkdir(parents=True, exist_ok=True)
                bm25.save(directory)
                stamp.write_text(tag)
                self._cache["bm25"] = bm25
        return self._cache["bm25"]  # type: ignore[return-value]

    def _dense(self) -> DenseRetriever:
        return self._cache.setdefault("dense", DenseRetriever(self.index, self.embedder))  # type: ignore[return-value]

    def _reranker(self) -> CrossEncoderReranker:
        if "reranker" not in self._cache:
            self._cache["reranker"] = CrossEncoderReranker(self.reranker_model)
        return self._cache["reranker"]  # type: ignore[return-value]

    def get(self, mode: Mode, use_filters: bool = False) -> Retriever:
        retriever: Retriever
        if mode == "bm25":
            retriever = self._bm25()
        elif mode == "dense":
            retriever = self._dense()
        elif mode == "hybrid":
            retriever = HybridRetriever(self._bm25(), self._dense())
        elif mode == "dense+rerank":
            retriever = RerankRetriever(self._dense(), self._reranker())
        elif mode == "hybrid+rerank":
            retriever = RerankRetriever(
                HybridRetriever(self._bm25(), self._dense()), self._reranker()
            )
        else:
            raise ValueError(f"unknown retrieval mode {mode!r}; choose from {', '.join(MODES)}")
        return FilteredRetriever(retriever, self.index.chunks) if use_filters else retriever
