"""Rewrite a question into what the filings actually say, before searching.

People ask about a "cash reserve" or "staff"; the filings say "cash and cash equivalents",
"gross cash" and "headcount". Neither BM25 nor a small embedding model bridges that gap
reliably, so a short glossary appends the filing terms to the query. The rewrite only
feeds retrieval; the LLM still sees the question as asked.

For a question naming several companies, `for_company` drops the other companies' names
so each per-company search is about one company.
"""

from __future__ import annotations

import re

from ragqa.filters import company_aliases

# (everyday wording, filing terms to add). Only wording the filings themselves don't use:
# expanding a term they do use ("profit", "employees", "dividend") just dilutes a precise
# question, which the gold-set evaluation showed.
GLOSSARY: list[tuple[str, str]] = [
    (
        r"\bcash (reserves?|pile|balance|holdings?)\b|\bhow much cash\b|\bmore cash\b"
        r"|\bcash[- ]rich\b",
        "gross cash net cash cash and cash equivalents",
    ),
    (r"\b(staff|workforce|staff strength|number of people)\b", "headcount total employees"),
    # The two companies word it differently: "Total Number of Employees" (Wipro annual
    # report) vs "Total People Count" (HCLTech releases).
    (r"\bhead ?count\b", "total number of employees total people count"),
    (r"\b(bottom line)\b", "net income profit after tax"),
    (r"\b(sales|turnover|top line)\b", "revenue"),
    (r"\b(churn|people leaving|quit rate)\b", "attrition"),
    (r"\bdebt\b", "borrowings"),
]


def expand(query: str) -> str:
    """The query plus the filing terms for any everyday wording it uses."""
    q = query.lower()
    extra = [terms for pattern, terms in GLOSSARY if re.search(pattern, q)]
    return f"{query} {' '.join(extra)}" if extra else query


def for_company(query: str, company: str) -> str:
    """The query with every other company's name removed (case-insensitive)."""
    out = query
    for name, patterns in company_aliases().items():
        if name == company:
            continue
        for p in patterns:
            out = re.sub(p, " ", out, flags=re.I)
    out = re.sub(r"\s+(or|and|vs\.?|versus)\s*(?=[?.,]|$)", " ", out, flags=re.I)
    out = re.sub(r"\s+", " ", out).strip()
    return re.sub(r"\s+([?.,;:])", r"\1", out)
