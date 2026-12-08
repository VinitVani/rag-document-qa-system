"""Crawl company investor-relations pages and write data/manifest.json.

Usage: uv run --group scripts python scripts/build_manifest.py

Each PDF link becomes a manifest entry with its company, title (the link text), document
type, fiscal year and quarter, taken from the page structure rather than the file name
(HCLTech names files like "FinancialResults_1.pdf"). Fiscal years are Indian (April to
March): "2026-2027" -> FY27.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin

import httpx
from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "manifest.json"
USER_AGENT = "ragqa-research/0.1 (document Q&A dataset index)"


@dataclass
class Doc:
    id: str
    company: str
    title: str
    doc_type: str
    fiscal_year: str  # "FY27", or "" if unknown
    quarter: str  # "Q2", or "" for annual / unknown
    period: str  # "Q2 FY27" / "FY26" / ""
    url: str


# --- classification --------------------------------------------------------

QUARTER_WORDS = r"(first|second|third|fourth) quarter|quarter ?[1-4]\b"
DOC_TYPES = [  # first match wins
    ("announcement", r"to announce|will announce"),
    ("agm", r"general meeting|\bagm\b|postal ballot|e-?voting|notice of"),
    ("earnings_call", r"transcript|earnings[- _]?call|conference call|analyst call"),
    ("form_20f", r"\b20-?f\b"),
    (
        "sustainability_report",
        r"sustainab|brsr|business responsibility|\besg\b|\bbrr\b|\bgri\b|assurance|greenhouse",
    ),
    (
        "regulatory_filing",
        r"annual return|mgt-?7|rule 5|\bsebi\b|section 212|disclosure|slavery|clarification",
    ),
    (
        "annual_report",
        r"annual[- _]?report|integrated[- _]annual|directors'? report|complete report"
        r"|wipro overview|non-financials|governance report",
    ),
    ("investor_presentation", r"presentation|\bppt\b|media"),
    ("datasheet", r"data ?sheet|fact ?sheet|analyst data|business performance"),
    (
        "press_release",
        rf"press[- _]?release|investor[- _]?release|earnings release|announced|{QUARTER_WORDS}",
    ),
    (
        "financial_statements",
        r"financial|ifrs|ind ?as|us ?gaap|regulation[- _]?33|consolidated|standalone|audited"
        r"|balance sheet|profit",
    ),
    ("press_release", r"results"),
]


def classify(title: str, filename: str) -> str:
    """Classify by the link text first; fall back to the file name."""
    for text in (title.lower(), filename.lower().replace("_", " ").replace("-", " ")):
        for doc_type, pattern in DOC_TYPES:
            if re.search(pattern, text):
                return doc_type
    return "other"


def fiscal_year(text: str) -> str:
    """'2010-2011', '2010 - 2011', '2025-26', 'FY 2010-11', 'heading-2009-10' -> 'FY11'.

    The two years must be consecutive, so upload folders like '2026-09/' (year-month)
    are not mistaken for FY09.
    """
    for m in re.finditer(r"(?<!\d)(19|20)(\d{2})\s*[-–]\s*(?:19|20)?(\d{2})(?!\d)", text):
        if int(m.group(3)) == (int(m.group(2)) + 1) % 100:
            return f"FY{m.group(3)}"
    m = re.search(r"\bfy\s*'?(\d{2})\b", text, re.IGNORECASE)
    return f"FY{m.group(1)}" if m else ""


def quarter(text: str) -> str:
    m = re.search(r"\bq([1-4])\b", text, re.IGNORECASE)
    return f"Q{m.group(1)}" if m else ""


def make_doc(
    company: str, url: str, title: str, context: str, used_ids: set[str], default_fy: str = ""
) -> Doc:
    title = re.sub(r"\s*\(PDF\)\s*", " ", title).strip() or Path(unquote(url)).stem
    fname = Path(unquote(url)).stem
    doc_type = classify(title, fname)
    fy = fiscal_year(context) or fiscal_year(title) or fiscal_year(fname) or default_fy
    q = (
        ""
        if doc_type in {"annual_report", "form_20f", "sustainability_report"}
        else (quarter(context) or quarter(title) or quarter(fname))
    )
    period = f"{q} {fy}".strip()

    slug = re.sub(r"[^a-z0-9]+", "-", f"{company} {fy} {q} {fname}".lower()).strip("-")[:90]
    doc_id, n = slug, 2
    while doc_id in used_ids:
        doc_id, n = f"{slug}-{n}", n + 1
    used_ids.add(doc_id)
    return Doc(doc_id, company, title, doc_type, fy, q, period, url)


def _pdf_links(soup: BeautifulSoup) -> list[Tag]:
    return [a for a in soup.find_all("a", href=True) if ".pdf" in a["href"].lower()]


# --- site parsers ------------------------------------------------------------


def parse_wipro(html: str, base: str, used: set[str]) -> list[Doc]:
    """Wipro: each block has an <h2> like 'Quarterly Results 2026-2027, Q2'."""
    docs = []
    for a in _pdf_links(BeautifulSoup(html, "html.parser")):
        heading = a.find_previous(["h2", "h3"])
        context = heading.get_text(" ", strip=True) if heading else ""
        context += " " + a["href"]  # path has the year folder, e.g. /2010-2011/q3/
        docs.append(
            make_doc("Wipro", urljoin(base, a["href"]), a.get_text(" ", strip=True), context, used)
        )
    return docs


def parse_hcltech(html: str, base: str, used: set[str]) -> list[Doc]:
    """HCLTech: an accordion card per fiscal year, a box per quarter, a link per document."""
    docs = []
    for a in _pdf_links(BeautifulSoup(html, "html.parser")):
        card = a.find_parent(class_="card")
        header = card.find(class_="card-header") if card else None
        box = a.find_parent(class_="ir-financials-box")
        qtag = box.find(class_="financial-quarter") if box else None
        context = " ".join(
            filter(
                None,
                [
                    header.get("id", "") if header else "",
                    header.get_text(" ", strip=True) if header else "",
                    qtag.get_text(" ", strip=True) if qtag else "",
                ],
            )
        )
        docs.append(
            make_doc(
                "HCLTech", urljoin(base, a["href"]), a.get_text(" ", strip=True), context, used
            )
        )
    return docs


def parse_hcltech_annual(html: str, base: str, used: set[str]) -> list[Doc]:
    """HCLTech annual-report page: 'Annual Report 2025-26' followed by its companions
    ('Annual Return', 'AGM Transcript - 2026', ...), which inherit that fiscal year."""
    docs, current_fy = [], ""
    for a in _pdf_links(BeautifulSoup(html, "html.parser")):
        title = a.get_text(" ", strip=True)
        if re.search(r"annual report", title, re.IGNORECASE) and fiscal_year(title):
            current_fy = fiscal_year(title)
        docs.append(
            make_doc("HCLTech", urljoin(base, a["href"]), title, title, used, default_fy=current_fy)
        )
    return docs


SOURCES = [
    ("Wipro", "https://www.wipro.com/investors/quarterly-results/", parse_wipro),
    ("Wipro", "https://www.wipro.com/investors/annual-reports/", parse_wipro),
    ("HCLTech", "https://www.hcltech.com/investors/results-reports", parse_hcltech),
    ("HCLTech", "https://www.hcltech.com/investor-relations/annual-report", parse_hcltech_annual),
]


def main() -> int:
    docs: list[Doc] = []
    seen_urls: set[str] = set()
    used_ids: set[str] = set()
    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=60) as c:
        for company, page, parser in SOURCES:
            resp = c.get(page)
            resp.raise_for_status()
            found = 0
            for d in parser(resp.text, page, used_ids):
                if d.url not in seen_urls:
                    seen_urls.add(d.url)
                    docs.append(d)
                    found += 1
            print(f"{company:8s} {found:4d} PDFs  {page}")

    manifest = {
        "description": "Investor-relations PDFs of Indian listed IT services companies.",
        "companies": {
            "Wipro": {
                "listing": "NSE: WIPRO, BSE: 507685, NYSE: WIT",
                "ir": "https://www.wipro.com/investors/",
            },
            "HCLTech": {
                "listing": "NSE: HCLTECH, BSE: 532281",
                "ir": "https://www.hcltech.com/investors",
            },
        },
        "note": "Public documents, not redistributed here; run scripts/download_data.py.",
        "documents": [asdict(d) for d in docs],
    }
    OUT.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")

    print(f"\n{len(docs)} documents -> {OUT.relative_to(ROOT)}")
    print("by type:", dict(Counter(d.doc_type for d in docs).most_common()))
    print("no fiscal year:", sum(1 for d in docs if not d.fiscal_year))
    return 0


if __name__ == "__main__":
    sys.exit(main())
