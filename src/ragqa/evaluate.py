"""Retrieval evaluation against the gold question set (eval/qa_gold.jsonl).

Each gold item was written from one chunk, but in this corpus the same figure is often
printed in several places: the press release, the investor deck and the data sheet of
the same quarter, and again as the comparative column a year later. Scoring only the
source chunk would punish a retriever for finding an equally good passage. So a
retrieved chunk is relevant when it is

* the source chunk itself, or
* from the same company, contains the answer string, and belongs to the question's
  fiscal year or the next one (where it appears as the prior-year comparative).

Answers were chosen to be distinctive (multi-digit figures, names), and the gold builder
records how many chunks match each answer so over-broad ones can be spotted.
"""

from __future__ import annotations

import json
import math
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ragqa.ingest import Chunk
    from ragqa.retrieve import Retriever


@dataclass
class GoldItem:
    id: str
    split: str
    question: str
    answer: str
    company: str
    fiscal_year: str
    quarter: str
    period_style: str
    doc_type: str
    gold_chunk_id: str
    gold_doc_id: str
    gold_page_label: str
    relevant_count: int = 0
    notes: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> GoldItem:
        names = cls.__dataclass_fields__
        return cls(**{k: v for k, v in d.items() if k in names})


def load_gold(path: Path, split: str | None = None) -> list[GoldItem]:
    items = [GoldItem.from_dict(json.loads(line)) for line in path.open() if line.strip()]
    return [i for i in items if split in (None, "all", i.split)]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _next_fy(fy: str) -> str:
    return f"FY{(int(fy[2:]) + 1) % 100:02d}" if re.fullmatch(r"FY\d{2}", fy) else ""


def is_relevant(item: GoldItem, chunk: Chunk) -> bool:
    if chunk.chunk_id == item.gold_chunk_id:
        return True
    if chunk.company != item.company:
        return False
    if item.fiscal_year and chunk.fiscal_year not in (item.fiscal_year, _next_fy(item.fiscal_year)):
        return False
    return normalize(item.answer) in normalize(chunk.text)


def relevant_ids(item: GoldItem, chunks: list[Chunk]) -> set[str]:
    return {c.chunk_id for c in chunks if is_relevant(item, c)}


def hit_at(ranked: list[bool], k: int) -> float:
    return float(any(ranked[:k]))


def reciprocal_rank(ranked: list[bool], k: int) -> float:
    return next((1.0 / (i + 1) for i, rel in enumerate(ranked[:k]) if rel), 0.0)


def ndcg_at(ranked: list[bool], k: int, n_relevant: int) -> float:
    dcg = sum(1.0 / math.log2(i + 2) for i, rel in enumerate(ranked[:k]) if rel)
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, n_relevant)))
    return dcg / ideal if ideal else 0.0


@dataclass
class QueryResult:
    id: str
    config: str
    rank: int  # 1-based rank of the first relevant chunk, 0 if none in the top k
    hit5: float
    rr10: float
    ndcg5: float
    doc_hit5: float  # the source document itself is in the top 5
    ms: float

    def to_dict(self) -> dict:
        return asdict(self)


def run(
    retriever: Retriever,
    items: list[GoldItem],
    chunks: list[Chunk],
    config: str,
    depth: int = 10,
    relevant: dict[str, set[str]] | None = None,
) -> list[QueryResult]:
    """Score one retrieval configuration on every gold item."""
    results = []
    for item in items:
        rel = relevant[item.id] if relevant else relevant_ids(item, chunks)
        start = time.perf_counter()
        hits = retriever.retrieve(item.question, depth)
        ms = (time.perf_counter() - start) * 1000
        ranked = [h.chunk.chunk_id in rel for h in hits]
        first = next((i + 1 for i, r in enumerate(ranked) if r), 0)
        results.append(
            QueryResult(
                id=item.id,
                config=config,
                rank=first,
                hit5=hit_at(ranked, 5),
                rr10=reciprocal_rank(ranked, 10),
                ndcg5=ndcg_at(ranked, 5, len(rel)),
                doc_hit5=float(any(h.chunk.doc_id == item.gold_doc_id for h in hits[:5])),
                ms=ms,
            )
        )
    return results


def summarize(results: list[QueryResult]) -> dict[str, float]:
    n = len(results) or 1
    ms = sorted(r.ms for r in results) or [0.0]
    return {
        "n": len(results),
        "recall@5": sum(r.hit5 for r in results) / n,
        "mrr@10": sum(r.rr10 for r in results) / n,
        "ndcg@5": sum(r.ndcg5 for r in results) / n,
        "doc@5": sum(r.doc_hit5 for r in results) / n,
        "p50_ms": ms[len(ms) // 2],
    }
