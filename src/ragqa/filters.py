"""Query-aware metadata filters.

The corpus holds 27 years of near-identical quarterly filings, so a
question's company and period matter as much as its wording. A cross-encoder will happily
rank "Q2 FY24 large deal bookings" above "Q2 FY27 large deal bookings" for a Q2 FY27
question. This module reads the company, fiscal year and quarter out of the question and
turns them into an allow-list of chunks.

Indian fiscal years run April to March: FY27 = April 2026 to March 2027, so
Q1 = Apr-Jun, Q2 = Jul-Sep, Q3 = Oct-Dec, Q4 = Jan-Mar.

Not every company has always done so. HCLTech's fiscal year ran July to June until the
Companies Act 2013 forced a March year end: FY15 = July 2014 to June 2015, then FY16 was a
nine-month transition year (July 2015 to March 2016, quarters Q1-Q3), and from FY17 it is
April to March. So a calendar date ("quarter ended March 31, 2015") resolves to a
different (FY, quarter) label per company, while an explicit label ("Q3 FY15") is already
in the company's own numbering and is matched as written.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np

from ragqa.companies import companies as known_companies

if TYPE_CHECKING:
    from ragqa.ingest import Chunk


def company_aliases() -> dict[str, list[str]]:
    """Company name -> regexes that find it in a question (from ragqa.companies)."""
    return {name: c.patterns() for name, c in known_companies().items()}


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


# Words that ask for the present state when no period is named. Bare "current" is left
# out: filings use it constantly as accounting jargon ("current assets").
_RECENCY = re.compile(r"\b(latest|most recent|recently|currently|now|today|at present)\b")


def fy_sort_key(fy: str) -> int:
    """FY99 -> 1999, FY27 -> 2027; anything else sorts first."""
    m = re.fullmatch(r"FY(\d{2})", fy)
    if not m:
        return 0
    yy = int(m.group(1))
    return 2000 + yy if yy < 50 else 1900 + yy


def latest_fiscal_years(chunks: Sequence[Chunk], n: int = 2) -> dict[str, frozenset[str]]:
    """Each company's n most recent fiscal years in the corpus."""
    years: dict[str, set[str]] = {}
    for c in chunks:
        if fy_sort_key(c.fiscal_year):
            years.setdefault(c.company, set()).add(c.fiscal_year)
    return {company: frozenset(sorted(fys, key=fy_sort_key)[-n:]) for company, fys in years.items()}


def fy_quarter_for(month: int, year: int, company: str = "") -> tuple[str, str]:
    """Calendar month/year -> the company's (FYxx, Qn). September 2026 -> (FY27, Q2)."""
    known = known_companies().get(company)
    start = known.fiscal_year_start(year, month) if known else 4
    # A fiscal year is named for the calendar year it ends in; one starting in January
    # ends in the same year.
    fy = year + 1 if start > 1 and month >= start else year
    quarter = (month - start) % 12 // 3 + 1
    return f"FY{fy % 100:02d}", f"Q{quarter}"


@dataclass(frozen=True)
class QueryFilters:
    companies: frozenset[str] = field(default_factory=frozenset)
    fiscal_years: frozenset[str] = field(default_factory=frozenset)
    quarters: frozenset[str] = field(default_factory=frozenset)
    # Calendar dates resolved per company: (company, FYxx, Qn or "").
    periods: frozenset[tuple[str, str, str]] = field(default_factory=frozenset)
    # No period named, but the question wants the present ("which has more cash?", "latest
    # headcount"): restrict to each company's most recent fiscal years.
    latest: bool = False

    def is_empty(self) -> bool:
        return not (
            self.companies or self.fiscal_years or self.quarters or self.periods or self.latest
        )

    def names_period(self) -> bool:
        return bool(self.fiscal_years or self.quarters or self.periods)

    def describe(self) -> str:
        periods = sorted({f"{c} {q} {fy}".replace("  ", " ") for c, fy, q in self.periods})
        parts = [
            ", ".join(sorted(self.companies)),
            ", ".join(sorted(self.quarters)),
            ", ".join(sorted(self.fiscal_years)),
            ", ".join(periods),
            "latest period" if self.latest else "",
        ]
        return " | ".join(p for p in parts if p) or "none"

    def mask(
        self,
        chunks: Sequence[Chunk],
        latest_years: dict[str, frozenset[str]] | None = None,
    ) -> np.ndarray:
        """Boolean array: which chunks satisfy every constraint that was found."""
        keep = np.ones(len(chunks), dtype=bool)
        if self.latest:
            latest_years = latest_years if latest_years is not None else latest_fiscal_years(chunks)
            keep &= np.fromiter(
                (c.fiscal_year in latest_years.get(c.company, ()) for c in chunks),
                bool,
                len(chunks),
            )
        if self.companies:
            keep &= np.fromiter((c.company in self.companies for c in chunks), bool, len(chunks))
        if self.fiscal_years:
            keep &= np.fromiter(
                (c.fiscal_year in self.fiscal_years for c in chunks), bool, len(chunks)
            )
        if self.quarters:
            # Year-end figures (headcount, annual profit) live in annual documents, which
            # carry no quarter: a Q4 question also searches its year's annual documents.
            q4 = "Q4" in self.quarters
            keep &= np.fromiter(
                (c.quarter in self.quarters or (q4 and not c.quarter) for c in chunks),
                bool,
                len(chunks),
            )
        if self.periods:
            keep &= np.fromiter(
                (
                    (c.company, c.fiscal_year, c.quarter) in self.periods
                    or (c.company, c.fiscal_year, "") in self.periods
                    or (not c.quarter and (c.company, c.fiscal_year, "Q4") in self.periods)
                    for c in chunks
                ),
                bool,
                len(chunks),
            )
        return keep


def parse_filters(query: str) -> QueryFilters:
    q = query.lower()
    companies = {
        name
        for name, patterns in company_aliases().items()
        if any(re.search(p, q) for p in patterns)
    }
    years: set[str] = set()
    quarters: set[str] = set()
    periods: set[tuple[str, str, str]] = set()

    # "quarter ended September 30, 2026", "September 2026 quarter", "Sep 2026"
    wants_quarter = "quarter" in q or re.search(r"\bq[1-4]\b", q)
    for m in re.finditer(rf"\b({_MONTH_RE})\.?\s*(?:\d{{1,2}},?\s*)?((?:19|20)\d{{2}})\b", q):
        for company in companies or company_aliases():
            fy, quarter = fy_quarter_for(MONTHS[m.group(1)], int(m.group(2)), company)
            periods.add((company, fy, quarter if wants_quarter else ""))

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

    names_period = bool(years or quarters or periods)
    latest = not names_period and (len(companies) > 1 or bool(_RECENCY.search(q)))
    return QueryFilters(
        frozenset(companies), frozenset(years), frozenset(quarters), frozenset(periods), latest
    )
