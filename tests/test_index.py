import pytest
from typer.testing import CliRunner

from ragqa.cli import app
from ragqa.embeddings import MockEmbedder
from ragqa.index import IndexMismatchError, VectorIndex
from ragqa.ingest import Chunk
from tests.pdfutil import write_pdf


def _chunk(i: int, text: str) -> Chunk:
    return Chunk(f"doc:p{i}:c0", "doc", "Annual Report", "annual_report", "FY26", i, str(i), text)


CHUNKS = [
    _chunk(1, "Revenue from IT services grew in the Americas region."),
    _chunk(2, "The board recommended a final dividend per equity share."),
    _chunk(3, "Employee attrition fell and headcount rose during the year."),
]


def test_build_search_and_round_trip(tmp_path):
    emb = MockEmbedder()
    index = VectorIndex.build(CHUNKS, emb, batch_size=2)
    assert index.meta["num_chunks"] == 3
    assert index.meta["embedder"] == emb.name

    hits = index.search(emb.embed_query("dividend per share"), k=2)
    assert hits[0].chunk.page == 2
    assert hits[0].score >= hits[1].score

    index.save(tmp_path)
    loaded = VectorIndex.load(tmp_path, emb)
    assert loaded.chunks == CHUNKS
    assert loaded.search(emb.embed_query("attrition headcount"), k=1)[0].chunk.page == 3


def test_k_larger_than_index():
    emb = MockEmbedder()
    hits = VectorIndex.build(CHUNKS, emb).search(emb.embed_query("revenue"), k=50)
    assert len(hits) == 3


def test_load_rejects_different_embedder(tmp_path):
    VectorIndex.build(CHUNKS, MockEmbedder(dim=256)).save(tmp_path)
    with pytest.raises(IndexMismatchError):
        VectorIndex.load(tmp_path, MockEmbedder(dim=128))


def test_load_missing_index(tmp_path):
    with pytest.raises(FileNotFoundError, match="ragqa ingest"):
        VectorIndex.load(tmp_path / "nope")


def test_build_empty():
    with pytest.raises(ValueError):
        VectorIndex.build([], MockEmbedder())


def test_cli_ingest_then_search(tmp_path):
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    write_pdf(
        pdf_dir / "report.pdf",
        [
            ["Total revenue for the year was 89,000 crore rupees, up four percent."],
            ["The company announced a share buyback of 15,000 crore rupees."],
        ],
    )
    runner = CliRunner()
    res = runner.invoke(app, ["ingest", str(pdf_dir), "--index-dir", str(tmp_path / "idx")])
    assert res.exit_code == 0, res.output
    assert "2 chunks" in res.output

    res = runner.invoke(
        app, ["search", "share buyback", "-k", "1", "--index-dir", str(tmp_path / "idx")]
    )
    assert res.exit_code == 0, res.output
    assert "report, p. 2" in res.output
