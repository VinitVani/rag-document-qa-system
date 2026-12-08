import json

import pytest

from ragqa.ingest import (
    Chunk,
    DocMeta,
    Page,
    chunk_directory,
    chunk_pages,
    clean_page,
    find_boilerplate,
    infer_printed_labels,
    load_manifest,
    load_pdf,
)
from tests.pdfutil import write_pdf

HEADER = ["Acme Limited", "Internal - General Use"]


def _transcript_pages():
    return [
        HEADER + [f"Page {i} of 3", f"Speaker {i} said revenue grew {i} percent this quarter."]
        for i in range(1, 4)
    ]


def test_find_boilerplate_detects_repeated_headers():
    texts = ["\n".join(p) for p in _transcript_pages()]
    bp = find_boilerplate(texts)
    assert "Acme Limited" in bp
    assert "Internal - General Use" in bp
    assert not any("revenue" in line for line in bp)


def test_clean_page_strips_noise_and_fixes_rupee():
    text = "67\nAcme Limited\nNotes (I in millions, except per share data)\nreve-\nnue rose\n12"
    out = clean_page(text, {"Acme Limited"})
    assert out == "Notes (₹ in millions, except per share data)\nrevenue rose"


def test_load_pdf_removes_headers(tmp_path):
    pdf = write_pdf(tmp_path / "call.pdf", _transcript_pages())
    pages = load_pdf(pdf)
    assert [p.page for p in pages] == [1, 2, 3]
    assert pages[1].text == "Speaker 2 said revenue grew 2 percent this quarter."
    assert pages[0].doc_id == "call"


def test_infer_printed_labels_with_offset():
    pages = ["Cover page"] + [f"{i + 26}\nSection text on page {i}" for i in range(2, 8)]
    pages[4] = "Full-bleed photo page with no number"
    labels = infer_printed_labels(pages)
    assert labels[0] == "1 (pdf)"  # cover: no printed number, not guessed
    assert labels[1] == "28"  # PDF page 2 printed as 28
    assert labels[4] == "5 (pdf)"
    assert labels[6] == "33"


def test_infer_printed_labels_ignores_inconsistent_numbers():
    pages = ["12\nfoo", "3\nbar", "940\nbaz", "57\nqux"]  # numbers are data, not page numbers
    assert infer_printed_labels(pages) is None


def test_load_pdf_uses_printed_numbers(tmp_path):
    pdf = write_pdf(
        tmp_path / "ar.pdf",
        [[str(10 + i), f"Annual report body text for page {i}."] for i in range(4)],
    )
    pages = load_pdf(pdf)
    assert [p.label for p in pages] == ["10", "11", "12", "13"]
    assert [p.page for p in pages] == [1, 2, 3, 4]
    assert not pages[0].text.startswith("10")  # printed number stripped from the text


def test_chunks_stay_within_page_and_respect_size():
    long_text = " ".join(f"Sentence number {i} about operating margin." for i in range(200))
    pages = [Page("doc", 1, "10", long_text), Page("doc", 2, "11", "Short page " * 20)]
    meta = DocMeta(
        "doc",
        "Annual Report",
        company="Wipro",
        doc_type="annual_report",
        fiscal_year="FY26",
        period="FY26",
    )
    chunks = chunk_pages(pages, meta, chunk_size=300, chunk_overlap=50)

    assert all(len(c.text) <= 300 for c in chunks)
    assert {c.page for c in chunks} == {1, 2}
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    first = chunks[0]
    assert first.chunk_id == "doc:p1:c0"
    assert first.citation() == "Wipro: Annual Report (FY26), p. 10"
    assert (first.company, first.fiscal_year, first.period) == ("Wipro", "FY26", "FY26")
    assert first.context_header() == "Wipro | FY26 | annual report | Annual Report"
    assert first.index_text().startswith("Wipro | FY26 | annual report | Annual Report\n")


def test_citation_does_not_repeat_period_or_company():
    c = Chunk(
        "x:p1:c0", "x", "Wipro Q2 FY27 press release", "press_release", "Q2 FY27", 1, "3", "t"
    )
    assert c.citation() == "Wipro Q2 FY27 press release, p. 3"


def test_chunk_from_old_index_format():
    old = {
        "chunk_id": "a:p1:c0",
        "doc_id": "a",
        "title": "T",
        "doc_type": "d",
        "period": "",
        "page": 1,
        "page_label": "1",
        "text": "t",
        "removed_field": 1,
    }
    c = Chunk.from_dict(old)
    assert c.company == ""


def test_tiny_fragments_are_dropped():
    chunks = chunk_pages([Page("d", 1, "1", "Too short")], DocMeta("d", "D"))
    assert chunks == []


def test_chunk_directory_uses_manifest(tmp_path):
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    write_pdf(
        pdf_dir / "q2-call.pdf", [["Our IT services revenue was 2.61 billion dollars in Q2."]]
    )
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "id": "q2-call",
                        "title": "Q2 earnings call",
                        "doc_type": "earnings_call",
                        "period": "Q2 FY27",
                        "url": "https://example.com/q2.pdf",
                    }
                ]
            }
        )
    )
    assert load_manifest(manifest)["q2-call"].doc_type == "earnings_call"
    chunks = chunk_directory(pdf_dir, manifest)
    assert len(chunks) == 1
    assert chunks[0].title == "Q2 earnings call"
    assert chunks[0].period == "Q2 FY27"


def test_chunk_directory_without_pdfs(tmp_path):
    with pytest.raises(FileNotFoundError):
        chunk_directory(tmp_path)
