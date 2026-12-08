import numpy as np
import pytest

from ragqa.embeddings import MockEmbedder
from ragqa.index import Hit, VectorIndex
from ragqa.ingest import Chunk
from ragqa.retrieve import (
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    FilteredRetriever,
    HybridRetriever,
    RerankRetriever,
    rrf_fuse,
    tokenize,
)


def _c(i, text, company="Wipro", period="Q2 FY27"):
    return Chunk(
        f"d{i}:p1:c0",
        f"d{i}",
        "Press release",
        "press_release",
        period,
        1,
        "1",
        text,
        company=company,
        fiscal_year=period.split()[-1],
        quarter=period.split()[0] if " " in period else "",
    )


CHUNKS = [
    _c(0, "Large deal bookings were $674 million, down 58.6% QoQ."),
    _c(1, "Large deal bookings were $1,626 million.", period="Q1 FY27"),
    _c(2, "The gender pay parity ratio is 0.98.", period="FY26"),
    _c(3, "HCLTech revenue grew 3.1% in constant currency.", company="HCLTech"),
    _c(4, "Attrition was 14.2% on a trailing twelve month basis."),
]


def test_tokenize_keeps_numbers_and_decimals():
    assert tokenize("Revenue of $2,611.5 million in Q2 FY27, up 16.5%") == [
        "revenue",
        "2611.5",
        "million",
        "q2",
        "fy27",
        "up",
        "16.5",
    ]


def test_bm25_finds_exact_phrase_and_ignores_unknown_words():
    bm25 = BM25Retriever(CHUNKS)
    top = bm25.retrieve("gender pay parity ratio", k=2)
    assert top[0].chunk.chunk_id == "d2:p1:c0"
    assert bm25.retrieve("zzzunknownword", k=3) == []


def test_bm25_uses_context_header():
    # "HCLTech" only appears in the chunk's company field, i.e. its context header.
    top = BM25Retriever(CHUNKS).retrieve("hcltech constant currency", k=1)
    assert top[0].chunk.company == "HCLTech"


def test_bm25_save_load(tmp_path):
    BM25Retriever(CHUNKS).save(tmp_path / "bm25")
    loaded = BM25Retriever.load(tmp_path / "bm25", CHUNKS)
    assert loaded.retrieve("attrition", k=1)[0].chunk.chunk_id == "d4:p1:c0"


def test_rrf_rewards_agreement():
    a = [Hit(CHUNKS[0], 9.0), Hit(CHUNKS[1], 8.0), Hit(CHUNKS[2], 7.0)]
    b = [Hit(CHUNKS[2], 0.9), Hit(CHUNKS[0], 0.8), Hit(CHUNKS[3], 0.7)]
    fused = rrf_fuse([a, b], k=3)
    # d0 is rank 1 + rank 2; d2 is rank 3 + rank 1; d1 appears in one list only.
    assert [h.chunk.doc_id for h in fused] == ["d0", "d2", "d1"]
    assert fused[0].score == pytest.approx(1 / 61 + 1 / 62)


def test_hybrid_returns_k_unique():
    emb = MockEmbedder()
    dense = DenseRetriever(VectorIndex.build(CHUNKS, emb), emb)
    hits = HybridRetriever(BM25Retriever(CHUNKS), dense, depth=5).retrieve("deal bookings", k=3)
    assert len(hits) == 3
    assert len({h.chunk.chunk_id for h in hits}) == 3


class FakeCrossEncoder:
    """Scores a pair by whether the chunk mentions the quarter asked about."""

    def predict(self, pairs, batch_size=32):
        return [1.0 if ("Q2 FY27" in q and "Q2 FY27" in t) else 0.0 for q, t in pairs]


def test_rerank_reorders_by_cross_encoder_score():
    # Base retriever ranks the Q1 chunk first; the reranker should promote Q2.
    class Base:
        def retrieve(self, query, k, allowed=None):
            return [Hit(CHUNKS[1], 0.9), Hit(CHUNKS[0], 0.8)]

    reranker = CrossEncoderReranker(model="fake", model_obj=FakeCrossEncoder())
    hits = RerankRetriever(Base(), reranker, depth=10).retrieve("bookings in Q2 FY27", k=1)
    assert hits[0].chunk.chunk_id == "d0:p1:c0"


def test_rerank_empty():
    reranker = CrossEncoderReranker(model="fake", model_obj=FakeCrossEncoder())
    assert reranker.rerank("q", [], k=3) == []


def test_filtered_retriever_restricts_to_named_period():
    emb = MockEmbedder()
    dense = DenseRetriever(VectorIndex.build(CHUNKS, emb), emb)
    hits = FilteredRetriever(dense, CHUNKS).retrieve("Wipro large deal bookings Q1 FY27", k=3)
    assert [h.chunk.chunk_id for h in hits] == ["d1:p1:c0"]  # only Q1 FY27 Wipro chunk


def test_filtered_retriever_falls_back_when_nothing_matches():
    bm25 = BM25Retriever(CHUNKS)
    hits = FilteredRetriever(bm25, CHUNKS).retrieve("large deal bookings in FY05", k=2)
    assert len(hits) == 2  # FY05 isn't in the corpus: search everything instead


def test_bm25_and_dense_honour_mask():
    emb = MockEmbedder()
    allowed = np.array([False, True, False, False, False])
    assert [h.chunk.doc_id for h in BM25Retriever(CHUNKS).retrieve("bookings", 5, allowed)] == [
        "d1"
    ]
    dense = DenseRetriever(VectorIndex.build(CHUNKS, emb), emb)
    assert [h.chunk.doc_id for h in dense.retrieve("bookings", 5, allowed)] == ["d1"]


def test_filtered_retriever_balances_companies():
    from ragqa.retrieve import FilteredRetriever

    chunks = [
        Chunk(
            f"{co}{i}",
            co,
            "t",
            "press_release",
            "",
            1,
            "1",
            f"cash {co} {i}",
            company=co,
            fiscal_year="FY27",
        )
        for co in ("Wipro", "HCLTech")
        for i in range(5)
    ]

    class Ranked:
        """Ranks every Wipro chunk above every HCLTech chunk."""

        def retrieve(self, query, k=5, allowed=None):
            idx = [i for i in range(len(chunks)) if allowed is None or allowed[i]]
            return [Hit(chunks[i], 1.0) for i in idx][:k]

    hits = FilteredRetriever(Ranked(), chunks).retrieve("Wipro or HCLTech: more cash?", 4)
    assert [h.chunk.company for h in hits] == ["HCLTech", "Wipro", "HCLTech", "Wipro"]


def test_filtered_retriever_reports_fallback():
    from ragqa.retrieve import FilteredRetriever

    chunks = [
        Chunk(
            "w",
            "w",
            "t",
            "press_release",
            "",
            1,
            "1",
            "revenue",
            company="Wipro",
            fiscal_year="FY26",
            quarter="Q4",
        )
    ]

    class All:
        def retrieve(self, query, k=5, allowed=None):
            return [Hit(chunks[0], 1.0)]

    r = FilteredRetriever(All(), chunks)
    r.retrieve("Wipro revenue Q4 FY26")
    assert not r.last_fallback
    r.retrieve("Wipro revenue Q4 FY27")  # no such period in the corpus
    assert r.last_fallback


def _doc_chunk(cid, doc, doc_type, quarter, text, page=1):
    return Chunk(
        cid,
        doc,
        "t",
        doc_type,
        f"{quarter} FY26".strip(),
        page,
        str(page),
        text,
        company="Wipro",
        fiscal_year="FY26",
        quarter=quarter,
    )


class _InOrder:
    """Returns the allowed chunks in corpus order."""

    def __init__(self, chunks):
        self.chunks = chunks

    def retrieve(self, query, k=5, allowed=None):
        idx = [i for i in range(len(self.chunks)) if allowed is None or allowed[i]]
        return [Hit(self.chunks[i], 1.0) for i in idx][:k]


def test_retrieve_figure_reserves_slots_for_q4_summaries():
    from ragqa.retrieve import FilteredRetriever

    chunks = [
        _doc_chunk("ar1", "ar", "annual_report", "", "net income discussion 1"),
        _doc_chunk("ar2", "ar", "annual_report", "", "net income discussion 2"),
        _doc_chunk("q1", "pr-q1", "press_release", "Q1", "net income for the quarter"),
        _doc_chunk("q4", "pr-q4", "press_release", "Q4", "net income for the year"),
    ]
    f = FilteredRetriever(_InOrder(chunks), chunks)
    ids = [h.chunk.chunk_id for h in f.retrieve_figure("Wipro net income for FY26", 3)]
    assert ids == ["q4", "ar1", "ar2"]  # the Q4 summary first; Q1 is not a full-year source
    assert f.last_filters is not None and f.last_filters.fiscal_years == {"FY26"}


def test_widen_joins_the_rest_of_a_summary_page():
    from ragqa.retrieve import FilteredRetriever, join_overlapping

    assert join_overlapping("Results for the year: 1. Revenue", "1. Revenue 2. Net income") == (
        "Results for the year: 1. Revenue 2. Net income"
    )
    chunks = [
        _doc_chunk("c0", "pr", "press_release", "Q4", "Results for the year: 1. Revenue"),
        _doc_chunk("c1", "pr", "press_release", "Q4", "1. Revenue 2. Net income was 132.0"),
        _doc_chunk("c2", "pr", "press_release", "Q4", "Other page", page=2),
        _doc_chunk("a0", "ar", "annual_report", "", "Long filing text"),
    ]
    f = FilteredRetriever(_InOrder(chunks), chunks)
    wide = f.widen(Hit(chunks[0], 1.0))
    assert wide.chunk.text == "Results for the year: 1. Revenue 2. Net income was 132.0"
    assert wide.chunk.chunk_id == "c0"
    assert f.widen(Hit(chunks[3], 1.0)).chunk.text == "Long filing text"  # not a summary doc
