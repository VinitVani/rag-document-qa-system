"""Split compound questions into focused searches before retrieval.

"Which company had a bigger profit per employee, Wipro or HCLTech?" needs four facts from
four documents: each company's profit and each company's headcount. One search for the
whole question finds some of them; the model then fills the gap with whatever number is
nearby (shares outstanding, in one observed failure). So for compound questions an LLM
first writes up to four self-contained search queries, each about one company and one
figure; each is searched separately and the passages are pooled for the answer.

Simple lookups skip this step (and its LLM call): only comparisons, ratios and changes
over time are split, decided by a cheap pattern check.
"""

from __future__ import annotations

import json
import re

from ragqa.companies import company_names
from ragqa.filters import parse_filters
from ragqa.llm import LLM, Message

PLANNER_PROMPT = """You plan searches over the investor-relations filings of {companies} \
filings (annual reports, quarterly results, earnings calls).

Given a question that needs several facts, write the search queries that would find \
each fact. Rules:
- At most 4 queries. Each must be self-contained: name exactly one company, the figure \
in the filings' own words (e.g. "net income", "total headcount", "gross cash", "revenue"), \
and the period if the question gives one.
- If the question names no period, ask for the latest ("latest fiscal year").
- Ask for underlying figures, not derived ones: for "profit per employee" ask for profit \
and for headcount separately.

Reply with only a JSON list of strings, e.g.
["<Company> net income for fiscal year 2026", "<Company> total headcount at the end of \
fiscal year 2026"]"""

# Derived figures and changes over time. Plain comparatives ("higher", "more") are left
# out: they appear in single-fact questions too ("more than 50 leadership positions").
_COMPOUND = re.compile(
    r"\b(per (employee|head|person|capita)|ratio|compare[ds]?|comparison|versus|vs\.?|"
    r"difference between|change[ds]? (from|between)|growth (from|between)|"
    r"from (fy\s*'?\d{2,4}|\d{4}) to)\b",
    re.I,
)
MAX_QUERIES = 4


def is_compound(question: str) -> bool:
    """Comparisons across companies, ratios, and changes over time."""
    if len(parse_filters(question).companies) > 1:
        return True
    return bool(_COMPOUND.search(question))


def parse_queries(text: str) -> list[str]:
    m = re.search(r"\[.*\]", text, re.S)
    try:
        data = json.loads(m.group(0)) if m else []
    except json.JSONDecodeError:
        data = []
    queries = [q.strip() for q in data if isinstance(q, str) and q.strip()]
    return list(dict.fromkeys(queries))[:MAX_QUERIES]


def plan(question: str, llm: LLM) -> list[str]:
    """Sub-queries for a compound question; [] when not compound or the plan fails."""
    if not is_compound(question):
        return []
    system = PLANNER_PROMPT.format(companies=company_names())
    messages = [Message("system", system), Message("user", question)]
    return parse_queries(llm.complete(messages, max_tokens=300))
