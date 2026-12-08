"""Answer a question from retrieved passages, with numbered citations.

The retrieved chunks go into the prompt as numbered sources, each headed by its citation
("Wipro: Q2 FY27 press release, p. 3"). The model must answer only from them, cite every
claim as [n], and say so plainly when the sources do not contain the answer. The reply is
then checked: citations that point at no source are dropped and reported, and an answer
that cites nothing is flagged as unsupported.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from ragqa.calc import fill
from ragqa.companies import company_names
from ragqa.decompose import plan
from ragqa.index import Hit
from ragqa.llm import LLM, Message
from ragqa.retrieve import Retriever

NOT_FOUND = "I could not find this in the documents."

SYSTEM_PROMPT = """You answer questions about {companies} using only the numbered \
sources provided, which are excerpts from the companies' investor-relations filings.

Rules:
- Use only facts stated in the sources. Do not use outside knowledge, and do not guess.
- Cite every factual sentence with the number of the source it comes from, in square \
brackets, like [1] or [2][4]. Cite only sources that actually state the fact.
- Copy figures exactly as written, with their units and currency (for example \
"₹ in millions", "US$ million", "%"), and say which period they refer to.
- Check that a source is about the company and period the question asks for. Sources \
often show several periods side by side; take the figure from the right column.
- If the question names no period, answer with the most recent period in the sources \
and say which period that is.
- For a comparison, give each company's figure with its period and citation, then \
compare them. Before comparing, put both figures in the same unit and show the \
conversion: 1 crore = 10 million, 1 lakh = 100,000, 1 billion = 1,000 million. Do not \
convert between currencies; if the figures are in different currencies or for different \
periods, say so.
- If the sources disagree, say so and cite both.
- If answering needs a figure the sources do not give (for example an employee count \
for "profit per employee"), name the missing figure and stop. Never substitute a \
different quantity, such as shares outstanding for employees.
- Check units and periods before calculating: a quarter's figure is not a year's, and \
"₹ in millions" is not crores.
- If the sources do not contain the answer, reply with exactly: {not_found}
- Write plain text: no LaTeX, no formulas in brackets.
- Never do arithmetic yourself. Write every calculation as {{{{calc: expression}}}} with \
plain numbers in base units (put unit conversions inside the expression: crore = \
10000000, million = 1000000, lakh = 100000); the system replaces it with the exact \
result. Example: "₹16,642 crore / 227,181 employees = ₹{{{{calc: 16642 * 10000000 / \
227181}}}} per employee". Do not restate or round a computed value afterwards.
- Be concise: answer in one to four sentences, plus any arithmetic."""

CHECK_PROMPT = """You check one thing in a draft answer: that its conclusion agrees \
with its own computed numbers. The calculations were done by code after the draft was \
written, so the writer chose words like "higher", "more", "increased" or "decreased" \
before seeing the results, and may have chosen wrong.

Return the draft with only those comparison words and conclusions corrected to match \
the computed numbers. Keep every figure, unit, citation like [2] and sentence otherwise \
exactly as it is. Add no information. If the conclusion already agrees, return the \
draft unchanged. Reply with the answer text only."""


def check_messages(question: str, draft: str) -> list[Message]:
    user = f"Question: {question}\n\nDraft answer (numbers computed by code):\n{draft}"
    return [Message("system", CHECK_PROMPT), Message("user", user)]


_CITATION = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")


def format_sources(hits: list[Hit]) -> str:
    blocks = []
    for n, hit in enumerate(hits, 1):
        c = hit.chunk
        blocks.append(f"[{n}] {c.citation()}\n{c.text.strip()}")
    return "\n\n".join(blocks)


def build_messages(question: str, hits: list[Hit], note: str = "") -> list[Message]:
    user = f"Sources:\n\n{format_sources(hits)}\n\nQuestion: {question}"
    if note:
        user += f"\n\nNote: {note}"
    system = SYSTEM_PROMPT.format(companies=company_names(), not_found=NOT_FOUND)
    return [Message("system", system), Message("user", user)]


def parse_citations(text: str, n_sources: int) -> tuple[list[int], list[int]]:
    """Source numbers cited in the text, in order of first use: (valid, out of range)."""
    valid: list[int] = []
    invalid: list[int] = []
    for group in _CITATION.findall(text):
        for num in map(int, re.split(r"\s*[,;]\s*", group)):
            target = valid if 1 <= num <= n_sources else invalid
            if num not in target:
                target.append(num)
    return valid, invalid


_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def keeps_facts(draft: str, rewrite: str, n_sources: int) -> bool:
    """True if a rewrite has the draft's numbers and citations, so only wording changed."""

    def numbers(text: str) -> list[str]:
        return sorted(n.replace(",", "") for n in _NUMBER.findall(_CITATION.sub("", text)))

    return (
        bool(rewrite.strip())
        and numbers(rewrite) == numbers(draft)
        and parse_citations(rewrite, n_sources) == parse_citations(draft, n_sources)
    )


def is_not_found(text: str) -> bool:
    return NOT_FOUND.lower().rstrip(".") in text.lower()


@dataclass
class Answer:
    question: str
    text: str
    hits: list[Hit]
    cited: list[int] = field(default_factory=list)  # 1-based source numbers
    invalid_citations: list[int] = field(default_factory=list)
    not_found: bool = False
    filters: str = "none"
    model: str = ""
    sub_queries: list[str] = field(default_factory=list)
    calculations: int = 0  # {{calc: ...}} expressions computed in code
    retrieval_ms: float = 0.0
    generation_ms: float = 0.0

    @property
    def unsupported(self) -> bool:
        """An answer that makes claims but cites no source."""
        return not self.not_found and not self.cited

    def cited_hits(self) -> list[tuple[int, Hit]]:
        return [(n, self.hits[n - 1]) for n in self.cited]


class QAPipeline:
    """Retrieve, then generate a cited answer.

    With a planner LLM, compound questions (comparisons, ratios, changes over time) are
    first split into focused searches (see ragqa.decompose) whose passages are pooled.
    """

    def __init__(
        self,
        retriever: Retriever,
        llm: LLM,
        k: int = 6,
        max_tokens: int = 1024,
        planner: LLM | None = None,
        per_query_k: int = 3,
        max_passages: int = 10,
    ) -> None:
        self.retriever = retriever
        self.llm = llm
        self.k = k
        self.max_tokens = max_tokens
        self.planner = planner
        self.per_query_k = per_query_k
        self.max_passages = max_passages

    def _retrieve(self, question: str) -> tuple[list[Hit], list[str], str]:
        sub = plan(question, self.planner) if self.planner else []
        if not sub:
            hits = self.retriever.retrieve(question, self.k)
            filters = getattr(self.retriever, "last_filters", None)
            described = filters.describe() if filters else "off"
            if getattr(self.retriever, "last_fallback", False):
                described += " (no matching documents; searched everything)"
            return hits, [], described
        # One search per sub-query, interleaved so each fact gets its best passages first.
        # Sub-queries are single-figure lookups, so a retriever that can favour the
        # documents stating headline figures does (FilteredRetriever.retrieve_figure).
        search = getattr(self.retriever, "retrieve_figure", self.retriever.retrieve)
        per_query = [search(q, self.per_query_k) for q in sub]
        seen: set[str] = set()
        hits: list[Hit] = []
        for rank in range(self.per_query_k):
            for found in per_query:
                if rank < len(found) and found[rank].chunk.chunk_id not in seen:
                    seen.add(found[rank].chunk.chunk_id)
                    hits.append(found[rank])
        return hits[: self.max_passages], sub, "per sub-query"

    def ask(self, question: str) -> Answer:
        start = time.perf_counter()
        hits, sub, described = self._retrieve(question)
        retrieval_ms = (time.perf_counter() - start) * 1000

        if not hits:
            return Answer(
                question,
                NOT_FOUND,
                [],
                not_found=True,
                filters=described,
                model=self.llm.name,
                sub_queries=sub,
                retrieval_ms=retrieval_ms,
            )

        start = time.perf_counter()
        note = ""
        if "no matching documents" in described:
            note = (
                "The documents contain no filings for the company or period named in the "
                "question. The sources above are from other periods: do not present any of "
                "their figures as the answer for the period asked about."
            )
        messages = build_messages(question, hits, note)
        text = self.llm.complete(messages, max_tokens=self.max_tokens)
        text, calculations = fill(text.strip())
        if calculations and not is_not_found(text):
            checked = self.llm.complete(check_messages(question, text), max_tokens=self.max_tokens)
            if keeps_facts(text, checked, len(hits)):
                text = checked.strip()
        generation_ms = (time.perf_counter() - start) * 1000
        cited, invalid = parse_citations(text, len(hits))
        return Answer(
            question=question,
            text=text,
            hits=hits,
            cited=cited,
            invalid_citations=invalid,
            not_found=is_not_found(text),
            filters=described,
            model=self.llm.name,
            sub_queries=sub,
            calculations=calculations,
            retrieval_ms=retrieval_ms,
            generation_ms=generation_ms,
        )
