import json

import pytest

from ragqa.evaluate import (
    GoldItem,
    hit_at,
    is_relevant,
    load_gold,
    ndcg_at,
    reciprocal_rank,
    run,
    summarize,
)
from ragqa.index import Hit
from ragqa.ingest import Chunk


def chunk(cid, text, company="Wipro", fy="FY27", doc="d1"):
    return Chunk(cid, doc, "t", "press_release", "", 1, "1", text, company=company, fiscal_year=fy)


def item(**kw):
    base = dict(
        id="q1",
        split="test",
        question="What was Wipro's IT services revenue in Q2 FY27?",
        answer="2,611.3",
        company="Wipro",
        fiscal_year="FY27",
        quarter="Q2",
        period_style="label",
        doc_type="press_release",
        gold_chunk_id="gold",
        gold_doc_id="d1",
        gold_page_label="1",
    )
    return GoldItem(**{**base, **kw})


def test_relevance_rules():
    q = item()
    assert is_relevant(q, chunk("gold", "no answer here"))  # the source chunk always counts
    assert is_relevant(q, chunk("a", "revenue was $2,611.3\nmillion"))
    assert is_relevant(q, chunk("b", "prior year 2,611.3", fy="FY28"))  # comparative column
    assert not is_relevant(q, chunk("c", "2,611.3", fy="FY26"))
    assert not is_relevant(q, chunk("d", "2,611.3", company="HCLTech"))
    assert not is_relevant(q, chunk("e", "2,611"))
    assert is_relevant(item(fiscal_year=""), chunk("f", "2,611.3", fy="FY01"))


def test_metrics():
    ranked = [False, False, True, False, True]
    assert hit_at(ranked, 5) == 1.0 and hit_at(ranked, 2) == 0.0
    assert reciprocal_rank(ranked, 10) == pytest.approx(1 / 3)
    assert reciprocal_rank([False] * 10, 10) == 0.0
    assert ndcg_at([True], 5, 1) == 1.0
    assert ndcg_at([False, True], 5, 1) == pytest.approx(1 / 1.5849625)
    assert ndcg_at([False], 5, 0) == 0.0


def test_run_and_summarize():
    chunks = [chunk("gold", "IT services revenue 2,611.3"), chunk("x", "other", doc="d2")]

    class Fake:
        def retrieve(self, query, k=5, allowed=None):
            return [Hit(chunks[1], 0.9), Hit(chunks[0], 0.5)]

    results = run(Fake(), [item()], chunks, "fake")
    assert results[0].rank == 2
    assert results[0].rr10 == 0.5
    assert results[0].doc_hit5 == 1.0
    s = summarize(results)
    assert s["n"] == 1 and s["recall@5"] == 1.0 and s["mrr@10"] == 0.5


def test_load_gold_filters_split(tmp_path):
    path = tmp_path / "gold.jsonl"
    rows = [item(id="a").__dict__, {**item(id="b", split="dev").__dict__, "extra": 1}]
    path.write_text("\n".join(json.dumps(r) for r in rows))
    assert [i.id for i in load_gold(path, "test")] == ["a"]
    assert [i.id for i in load_gold(path, "dev")] == ["b"]
    assert len(load_gold(path, "all")) == 2
