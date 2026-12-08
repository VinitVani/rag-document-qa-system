import json

import pytest
from typer.testing import CliRunner

from ragqa.build import build_index, cache_dir_for
from ragqa.cli import app
from ragqa.embeddings import MockEmbedder
from ragqa.ingest import discover
from tests.pdfutil import write_pdf


class CountingEmbedder(MockEmbedder):
    def __init__(self):
        super().__init__()
        self.texts_embedded = 0

    def embed(self, texts):
        self.texts_embedded += len(texts)
        return super().embed(texts)


@pytest.fixture
def corpus(tmp_path):
    root = tmp_path / "raw"
    (root / "wipro").mkdir(parents=True)
    (root / "hcltech").mkdir()
    write_pdf(
        root / "wipro" / "wipro-q2.pdf",
        [["IT services revenue was 2,611 million dollars in the quarter."]],
    )
    write_pdf(
        root / "hcltech" / "hcl-q2.pdf",
        [["HCLTech revenue grew 3.1 percent in constant currency this quarter."]],
    )
    write_pdf(root / "wipro" / "scanned.pdf", [[]])  # a page with no text
    (root / "wipro" / "broken.pdf").write_bytes(b"%PDF-1.4 this is not really a pdf")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "id": "wipro-q2",
                        "company": "Wipro",
                        "title": "Press release",
                        "doc_type": "press_release",
                        "fiscal_year": "FY27",
                        "quarter": "Q2",
                        "period": "Q2 FY27",
                    },
                    {
                        "id": "hcl-q2",
                        "company": "HCLTech",
                        "title": "Investor Release",
                        "doc_type": "press_release",
                        "fiscal_year": "FY27",
                        "quarter": "Q2",
                        "period": "Q2 FY27",
                    },
                ]
            }
        )
    )
    return root, manifest


@pytest.mark.parametrize("workers", [1, 2])
def test_build_skips_broken_and_flags_empty(corpus, tmp_path, workers):
    root, manifest = corpus
    docs = discover(root, manifest)
    assert len(docs) == 4

    index, report = build_index(docs, MockEmbedder(), tmp_path / "cache", 1200, 200, workers)
    assert report.chunks == 2
    assert set(report.failed) == {"broken"}
    assert report.empty == ["scanned"]
    assert {c.company for c in index.chunks} == {"Wipro", "HCLTech"}
    # Context header is embedded, so the company name helps retrieval.
    emb = MockEmbedder()
    top = index.search(emb.embed_query("HCLTech revenue Q2 FY27"), k=1)[0]
    assert top.chunk.company == "HCLTech"


def test_second_build_uses_cache(corpus, tmp_path):
    root, manifest = corpus
    docs = discover(root, manifest)
    first = CountingEmbedder()
    _, r1 = build_index(docs, first, tmp_path / "cache", 1200, 200, workers=1)
    assert first.texts_embedded == 2
    assert r1.cached == 0

    second = CountingEmbedder()
    index, r2 = build_index(docs, second, tmp_path / "cache", 1200, 200, workers=1)
    assert second.texts_embedded == 0  # nothing re-embedded
    assert r2.cached == 3  # two docs with text + the empty one; the broken one is retried
    assert len(index.chunks) == 2


def test_cache_key_depends_on_settings(tmp_path):
    emb = MockEmbedder()
    a = cache_dir_for(tmp_path, emb, 1200, 200)
    assert a == cache_dir_for(tmp_path, emb, 1200, 200)
    assert a != cache_dir_for(tmp_path, emb, 800, 200)
    assert a != cache_dir_for(tmp_path, MockEmbedder(dim=128), 1200, 200)


def test_cli_ingest_reports_failures(corpus, tmp_path):
    root, manifest = corpus
    res = CliRunner().invoke(
        app,
        [
            "ingest",
            str(root),
            "--manifest",
            str(manifest),
            "--index-dir",
            str(tmp_path / "idx"),
            "--workers",
            "1",
        ],
    )
    assert res.exit_code == 0, res.output
    assert "Indexed 2 chunks from 2 documents" in res.output
    assert "1 documents failed to parse" in res.output
    report = json.loads((tmp_path / "idx" / "build_report.json").read_text())
    assert report["empty"] == ["scanned"]
