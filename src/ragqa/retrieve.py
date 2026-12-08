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
from dataclasses import replace
from itertools import zip_longest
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


# Short documents that state each period's headline figures (revenue, net income,
# headcount, attrition, cash) in a few lines. In a filtered search they compete with the
# 20-F and annual report of the same year, which repeat the same terms hundreds of times
# and fill most of the top 100, so a highlight list can rank below 150.
SUMMARY_DOC_TYPES = ("press_release", "datasheet", "investor_presentation")


class FilteredRetriever(Retriever):
    """Restricts any retriever to chunks matching the company/period named in the query.

    Falls back to the unfiltered search when the question names nothing, or when no chunk
    matches (e.g. a period the corpus doesn't cover), so filtering never empties a result.
    A question naming several companies is searched once per company and the results are
    interleaved, so one company cannot take every slot in a comparison. Queries are
    expanded with the filings' own terms first (see ragqa.query).
    """

    def __init__(
        self,
        base: Retriever,
        chunks: Sequence[Chunk],
        summary_types: Sequence[str] = SUMMARY_DOC_TYPES,
    ) -> None:
        self.base = base
        self.chunks = list(chunks)
        self.summary = np.fromiter(
            (c.doc_type in summary_types for c in self.chunks), bool, len(self.chunks)
        )
        self.q4 = np.fromiter((c.quarter == "Q4" for c in self.chunks), bool, len(self.chunks))
        self._pages: dict[tuple[str, int], list[Chunk]] | None = None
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

    def retrieve_figure(self, query: str, k: int = 3) -> list[Hit]:
        """Search for one headline figure: half the slots go to summary documents.

        For focused lookups ("Wipro net income for fiscal year 2026"), as written by the
        question planner. Results alternate between a search of summary documents (press
        releases, datasheets, investor presentations) and the ordinary search, starting
        with the summary search; a full-year question searches only the Q4 summaries.
        Single questions don't use this: on the general gold
        set it costs recall, because many answers are only in the long filings.
        """
        main = self.retrieve(query, k)
        filters, fallback = self.last_filters, self.last_fallback
        mask = self.summary
        if filters is not None and not filters.is_empty() and not fallback:
            mask = mask & filters.mask(self.chunks, self.latest_years)
            if filters.fiscal_years and not filters.quarters and not filters.periods:
                # A full-year figure: the year's totals are in the Q4 results, not Q1-Q3.
                annual = mask & self.q4
                mask = annual if annual.any() else mask
        summary = self.retrieve(query, k, mask) if mask.any() else []
        self.last_filters, self.last_fallback = filters, fallback
        out: list[Hit] = []
        seen: set[str] = set()
        for pair in zip_longest(summary, main):
            for hit in pair:
                if hit is not None and hit.chunk.chunk_id not in seen and len(out) < k:
                    seen.add(hit.chunk.chunk_id)
                    out.append(hit)
        return [self.widen(h) for h in out]

    def widen(self, hit: Hit, max_chars: int = 4000) -> Hit:
        """A summary-document hit, widened to the rest of its page (up to max_chars).

        Highlight lists are split across chunks, so the chunk that matches the search
        ("Results for the year ended March 31, 2026") is often the one before the figure
        ("6. Net income for the year was ..."). Summary pages are short (median about
        1,000 characters), so the whole page usually fits. Other hits are returned as-is.
        """
        if hit.chunk.doc_type not in SUMMARY_DOC_TYPES:
            return hit
        if self._pages is None:
            self._pages = {}
            for c in self.chunks:
                if c.doc_type in SUMMARY_DOC_TYPES:
                    self._pages.setdefault((c.doc_id, c.page), []).append(c)
        page = self._pages.get((hit.chunk.doc_id, hit.chunk.page), [hit.chunk])
        i = next((n for n, c in enumerate(page) if c.chunk_id == hit.chunk.chunk_id), 0)
        lo, hi = i, i + 1
        total = len(hit.chunk.text)
        # Grow forward first (the figures follow the heading), then backward.
        while True:
            if hi < len(page) and total + len(page[hi].text) <= max_chars:
                total += len(page[hi].text)
                hi += 1
            elif lo > 0 and total + len(page[lo - 1].text) <= max_chars:
                lo -= 1
                total += len(page[lo].text)
            else:
                break
        if (lo, hi) == (i, i + 1):
            return hit
        text = page[lo].text
        for c in page[lo + 1 : hi]:
            text = join_overlapping(text, c.text)
        return Hit(replace(hit.chunk, text=text), hit.score)


def join_overlapping(a: str, b: str, max_overlap: int = 400) -> str:
    """Concatenate two consecutive chunks, dropping the text they share."""
    for n in range(min(max_overlap, len(a), len(b)), 0, -1):
        if a.endswith(b[:n]):
            return a + b[n:]
    return a + "\n" + b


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
