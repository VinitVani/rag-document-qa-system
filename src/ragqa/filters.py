"""Query-aware metadata filters.

The corpus holds 27 years of near-identical quarterly filings from two companies, so a
question's company and period matter as much as its wording. A cross-encoder will happily
rank "Q2 FY24 large deal bookings" above "Q2 FY27 large deal bookings" for a Q2 FY27
question. This module reads the company, fiscal year and quarter out of the question and
turns them into an allow-list of chunks.

Indian fiscal years run April to March: FY27 = April 2026 to March 2027, so
Q1 = Apr-Jun, Q2 = Jul-Sep, Q3 = Oct-Dec, Q4 = Jan-Mar.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from ragqa.ingest import Chunk

COMPANY_ALIASES = {
    "Wipro": [r"\bwipro\b"],
    "HCLTech": [r"\bhcl ?tech\b", r"\bhcl technologies\b", r"\bhcl\b"],
}

MONTHS = {
    m: i
    for i, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        1,
    )
    for m in names
}
_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))


def fy_quarter_for(month: int, year: int) -> tuple[str, str]:
    """Calendar month/year -> Indian fiscal (FYxx, Qn). September 2026 -> (FY27, Q2)."""
    fy = year + 1 if month >= 4 else year
    quarter = {4: 1, 5: 1, 6: 1, 7: 2, 8: 2, 9: 2, 10: 3, 11: 3, 12: 3}.get(month, 4)
    return f"FY{fy % 100:02d}", f"Q{quarter}"


@dataclass(frozen=True)
class QueryFilters:
    companies: frozenset[str] = field(default_factory=frozenset)
    fiscal_years: frozenset[str] = field(default_factory=frozenset)
    quarters: frozenset[str] = field(default_factory=frozenset)

    def is_empty(self) -> bool:
        return not (self.companies or self.fiscal_years or self.quarters)

    def describe(self) -> str:
        parts = [
            ", ".join(sorted(self.companies)),
            ", ".join(sorted(self.quarters)),
            ", ".join(sorted(self.fiscal_years)),
        ]
        return " | ".join(p for p in parts if p) or "none"

    def mask(self, chunks: list[Chunk]) -> np.ndarray:
        """Boolean array: which chunks satisfy every constraint that was found."""
        keep = np.ones(len(chunks), dtype=bool)
        if self.companies:
            keep &= np.fromiter((c.company in self.companies for c in chunks), bool, len(chunks))
        if self.fiscal_years:
            keep &= np.fromiter(
                (c.fiscal_year in self.fiscal_years for c in chunks), bool, len(chunks)
            )
        if self.quarters:
            keep &= np.fromiter((c.quarter in self.quarters for c in chunks), bool, len(chunks))
        return keep


def parse_filters(query: str) -> QueryFilters:
    q = query.lower()
    companies = {
        name for name, patterns in COMPANY_ALIASES.items() if any(re.search(p, q) for p in patterns)
    }
    years: set[str] = set()
    quarters: set[str] = set()

    # "quarter ended September 30, 2026", "September 2026 quarter", "Sep 2026"
    for m in re.finditer(rf"\b({_MONTH_RE})\.?\s*(?:\d{{1,2}},?\s*)?((?:19|20)\d{{2}})\b", q):
        fy, quarter = fy_quarter_for(MONTHS[m.group(1)], int(m.group(2)))
        years.add(fy)
        if "quarter" in q or re.search(r"\bq[1-4]\b", q):
            quarters.add(quarter)

    # "FY27", "FY 27", "FY'27", "FY2027", "fiscal 2027"
    for m in re.finditer(r"\b(?:fy\s*'?|fiscal(?: year)?\s*)((?:19|20)?\d{2})\b", q):
        years.add(f"FY{int(m.group(1)) % 100:02d}")
    # "2026-27", "2026-2027"
    for m in re.finditer(r"\b(?:19|20)(\d{2})\s*[-–/]\s*(?:19|20)?(\d{2})\b", q):
        if int(m.group(2)) == (int(m.group(1)) + 1) % 100:
            years.add(f"FY{m.group(2)}")

    # "Q2", "second quarter"
    quarters.update(f"Q{n}" for n in re.findall(r"\bq([1-4])\b", q))
    for word, n in (("first", 1), ("second", 2), ("third", 3), ("fourth", 4)):
        if re.search(rf"\b{word} quarter\b", q):
            quarters.add(f"Q{n}")

    return QueryFilters(frozenset(companies), frozenset(years), frozenset(quarters))
