"""PDF loading, cleaning and chunking.

Chunks never cross page boundaries, so every chunk cites exactly one page.
"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

DEFAULT_CHUNK_SIZE = 1200  # characters (~300 tokens): fits bge-small's 512-token window
DEFAULT_CHUNK_OVERLAP = 200


@dataclass(frozen=True)
class DocMeta:
    doc_id: str
    title: str
    company: str = ""
    doc_type: str = "document"
    fiscal_year: str = ""
    quarter: str = ""
    period: str = ""
    source: str = ""


@dataclass(frozen=True)
class Page:
    doc_id: str
    page: int  # 1-based PDF page index
    label: str  # printed page label, e.g. "67" (falls back to the index)
    text: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    doc_type: str
    period: str
    page: int
    page_label: str
    text: str
    company: str = ""
    fiscal_year: str = ""
    quarter: str = ""

    def citation(self) -> str:
        source = self.title
        if self.period and self.period not in source:
            source = f"{source} ({self.period})"
        if self.company and self.company.lower() not in source.lower():
            source = f"{self.company}: {source}"
        return f"{source}, p. {self.page_label}"

    def context_header(self) -> str:
        """One line naming the company, period and document type.

        Prepended to the text we embed and keyword-index (not to the stored text): with 27
        years of near-identical quarterly filings, "revenue grew 2.1%" is meaningless unless
        the chunk also says whose revenue and which quarter.
        """
        parts = [self.company, self.period, self.doc_type.replace("_", " "), self.title]
        return " | ".join(p for p in parts if p)

    def index_text(self) -> str:
        return f"{self.context_header()}\n{self.text}"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Chunk:
        if d.keys() <= _CHUNK_FIELDS:  # the common case: written by to_dict()
            return cls(**d)
        return cls(**{k: v for k, v in d.items() if k in _CHUNK_FIELDS})


_CHUNK_FIELDS = frozenset(f.name for f in fields(Chunk))


# --- metadata ---------------------------------------------------------------


def load_manifest(path: Path) -> dict[str, DocMeta]:
    """Map doc_id -> metadata from a data/manifest.json file (empty if missing)."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    return {
        d["id"]: DocMeta(
            doc_id=d["id"],
            title=d.get("title", d["id"]),
            company=d.get("company", ""),
            doc_type=d.get("doc_type", "document"),
            fiscal_year=d.get("fiscal_year", ""),
            quarter=d.get("quarter", ""),
            period=d.get("period", ""),
            source=d.get("url", ""),
        )
        for d in data.get("documents", [])
    }


def meta_for(path: Path, manifest: dict[str, DocMeta]) -> DocMeta:
    return manifest.get(path.stem) or DocMeta(doc_id=path.stem, title=path.stem)


# --- cleaning ---------------------------------------------------------------

_RUPEE_GLYPH = re.compile(r"\(I in (millions|crores|lakhs|thousands)", re.IGNORECASE)
_PAGE_X_OF_Y = re.compile(r"^page \d+ of \d+$", re.IGNORECASE)
_BARE_NUMBER = re.compile(r"^\d{1,4}$")


def _norm_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def find_boilerplate(pages: Sequence[str], edge: int = 4, min_share: float = 0.5) -> set[str]:
    """Lines repeated in the first/last `edge` lines of at least `min_share` of pages."""
    if len(pages) < 3:
        return set()
    counts: Counter[str] = Counter()
    for text in pages:
        lines = [_norm_line(x) for x in text.splitlines() if x.strip()]
        counts.update(set(lines[:edge] + lines[-edge:]))
    threshold = max(2, int(len(pages) * min_share))
    return {line for line, n in counts.items() if n >= threshold}


def clean_page(text: str, boilerplate: set[str]) -> str:
    text = _RUPEE_GLYPH.sub(lambda m: f"(₹ in {m.group(1)}", text)
    lines = [_norm_line(x) for x in text.splitlines()]
    # Drop repeated headers/footers, "Page 3 of 15", and lone page numbers at the edges.
    kept = [ln for ln in lines if ln and ln not in boilerplate and not _PAGE_X_OF_Y.match(ln)]
    while kept and _BARE_NUMBER.match(kept[0]):
        kept.pop(0)
    while kept and _BARE_NUMBER.match(kept[-1]):
        kept.pop()
    text = "\n".join(kept)
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join words hyphenated across lines


def infer_printed_labels(pages: Sequence[str], min_share: float = 0.6) -> list[str] | None:
    """Recover printed page numbers from page text when the PDF has no label metadata.

    Looks for a bare number in the first/last two lines of each page and finds the dominant
    offset between it and the PDF page index (e.g. the FY26 Wipro annual report prints
    PDF page 41 as "67": offset 26). Pages that agree with the offset get the printed number;
    pages that don't (covers, inserts) get "<index> (pdf)" rather than a guessed number.
    Returns None when no consistent offset exists.
    """
    edge_numbers: dict[int, list[int]] = {}
    for i, text in enumerate(pages):
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        nums = [int(x) for x in lines[:2] + lines[-2:] if _BARE_NUMBER.match(x)]
        if nums:
            edge_numbers[i] = nums
    if len(edge_numbers) < 3:
        return None
    offsets = Counter(n - (i + 1) for i, nums in edge_numbers.items() for n in set(nums))
    offset, support = offsets.most_common(1)[0]
    if support < min_share * len(edge_numbers):
        return None
    return [
        str(i + 1 + offset) if (i + 1 + offset) in edge_numbers.get(i, []) else f"{i + 1} (pdf)"
        for i in range(len(pages))
    ]


# --- loading & chunking ----------------------------------------------------


def load_pdf(path: Path, doc_id: str | None = None) -> list[Page]:
    reader = PdfReader(path)
    raw = [p.extract_text() or "" for p in reader.pages]
    try:
        labels = list(reader.page_labels)
    except Exception:  # malformed label trees are common; fall back to indices
        labels = []
    # pypdf reports "1", "2", ... when there is no label tree; that tells us nothing.
    if len(labels) != len(raw) or labels == [str(i + 1) for i in range(len(raw))]:
        labels = infer_printed_labels(raw) or [str(i + 1) for i in range(len(raw))]

    boilerplate = find_boilerplate(raw)
    doc_id = doc_id or path.stem
    pages = []
    for i, text in enumerate(raw):
        cleaned = clean_page(text, boilerplate)
        if cleaned:
            pages.append(Page(doc_id=doc_id, page=i + 1, label=labels[i], text=cleaned))
    return pages


def chunk_pages(
    pages: Iterable[Page],
    meta: DocMeta,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    min_chars: int = 30,
) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", ", ", " ", ""],
    )
    chunks = []
    for page in pages:
        pieces = [p for p in splitter.split_text(page.text) if len(p.strip()) >= min_chars]
        for n, piece in enumerate(pieces):
            chunks.append(
                Chunk(
                    chunk_id=f"{meta.doc_id}:p{page.page}:c{n}",
                    doc_id=meta.doc_id,
                    title=meta.title,
                    doc_type=meta.doc_type,
                    period=meta.period,
                    page=page.page,
                    page_label=page.label,
                    text=piece.strip(),
                    company=meta.company,
                    fiscal_year=meta.fiscal_year,
                    quarter=meta.quarter,
                )
            )
    return chunks


def discover(pdf_dir: Path, manifest_path: Path | None = None) -> list[tuple[Path, DocMeta]]:
    """All PDFs under pdf_dir (recursively), paired with their manifest metadata."""
    pdfs = sorted(pdf_dir.rglob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDFs found in {pdf_dir}")
    manifest = load_manifest(manifest_path) if manifest_path else {}
    return [(pdf, meta_for(pdf, manifest)) for pdf in pdfs]


def chunk_document(
    path: Path,
    meta: DocMeta,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Chunk]:
    """Load, clean and chunk one PDF. Top-level so it can run in a worker process."""
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # malformed-PDF warnings are noise
    return chunk_pages(load_pdf(path, meta.doc_id), meta, chunk_size, chunk_overlap)


def chunk_directory(
    pdf_dir: Path,
    manifest_path: Path | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Chunk]:
    """Chunk every PDF in a folder, in this process (fine for small collections)."""
    chunks: list[Chunk] = []
    for pdf, meta in discover(pdf_dir, manifest_path):
        chunks.extend(chunk_document(pdf, meta, chunk_size, chunk_overlap))
    return chunks
