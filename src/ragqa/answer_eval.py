"""Answer-quality evaluation: is the generated answer right, and is it supported?

Three checks per answer:

* answer match (code): the gold answer's figures appear in the answer. Cheap and
  objective, but strict: "₹16,642 crore" vs gold "16,642" matches, "$2.25 bn" vs gold
  "$2.25 billion" does not, so it under-counts.
* correctness (LLM judge): does the answer give the gold answer for the question asked?
  correct / partial / wrong / not_found.
* faithfulness (LLM judge): is every factual claim supported by the passages it cites?

Out-of-scope questions (other companies, events that never happened) have no gold answer;
for those the only right response is "not found", scored as abstention.

A judge that grades its own provider's answers can be lenient, so the report also keeps
the code-based answer match, and the judge is shown the gold answer rather than asked to
know the facts itself.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass

from ragqa.generate import Answer
from ragqa.llm import LLM, Message

JUDGE_PROMPT = """You grade answers produced by a question-answering system over company \
filings. You are given the question, the reference answer, the system's answer, and the \
source passages the system cited.

Grade two things:

1. correctness - compare the system's answer with the reference answer:
   - "correct": states the reference answer (same figure; formatting or unit wording may \
differ, e.g. "16,642 crore" vs "₹16,642 Crores")
   - "partial": the right figure but for the wrong period or unit, or the right answer \
mixed with a wrong one
   - "wrong": a different answer
   - "not_found": the system said it could not find the answer
2. faithful - true only if every figure and claim in the system's answer appears in a \
cited passage as the same item, for the same period, in the same unit. A number copied \
from the wrong row or column (e.g. "loans and borrowings" given as "total liabilities", \
goodwill given as intangible assets), or with the wrong unit (thousands read as \
millions), is NOT faithful even though the digits appear in the passage. If the system \
said it could not find the answer, faithful is true.

Reply with only a JSON object:
{"correctness": "...", "faithful": true or false, "reason": "one short sentence"}"""

CORRECTNESS = ("correct", "partial", "wrong", "not_found")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in _NUMBER.findall(text)}


def answer_matches(gold: str, answer: str) -> bool:
    """Every number in the gold answer appears in the answer; else the gold text does."""
    nums = _numbers(gold)
    if nums:
        return nums <= _numbers(answer)
    return re.sub(r"\s+", " ", gold).strip().lower() in re.sub(r"\s+", " ", answer).lower()


def judge_messages(question: str, gold: str, answer: Answer) -> list[Message]:
    cited = "\n\n".join(
        f"[{n}] {h.chunk.citation()}\n{h.chunk.text.strip()}" for n, h in answer.cited_hits()
    )
    user = (
        f"Question: {question}\n\nReference answer: {gold}\n\n"
        f"System answer:\n{answer.text}\n\n"
        f"Cited passages:\n\n{cited or '(none)'}"
    )
    return [Message("system", JUDGE_PROMPT), Message("user", user)]


def parse_verdict(text: str) -> dict:
    """The judge's JSON, tolerating code fences or prose around it."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        data = {}
    correctness = str(data.get("correctness", "")).lower().strip()
    return {
        "correctness": correctness if correctness in CORRECTNESS else "unparsed",
        "faithful": bool(data.get("faithful", False)),
        "reason": str(data.get("reason", text[:200])),
    }


@dataclass
class AnswerResult:
    id: str
    kind: str  # "gold" or "out_of_scope"
    question: str
    gold: str
    answer: str
    cited: int
    not_found: bool
    unsupported: bool
    answer_match: bool
    correctness: str
    faithful: bool
    reason: str
    generation_ms: float

    def to_dict(self) -> dict:
        return asdict(self)


def grade(
    item_id: str, question: str, gold: str, answer: Answer, judge: LLM | None
) -> AnswerResult:
    if not gold:  # out of scope: only abstaining is right
        verdict = {
            "correctness": "not_found" if answer.not_found else "wrong",
            "faithful": answer.not_found,
            "reason": "should say not found",
        }
        kind = "out_of_scope"
    elif answer.not_found:
        verdict = {"correctness": "not_found", "faithful": True, "reason": "abstained"}
        kind = "gold"
    elif judge is None:
        verdict = {"correctness": "unjudged", "faithful": False, "reason": ""}
        kind = "gold"
    else:
        verdict = parse_verdict(
            judge.complete(judge_messages(question, gold, answer), max_tokens=300)
        )
        kind = "gold"
    return AnswerResult(
        id=item_id,
        kind=kind,
        question=question,
        gold=gold,
        answer=answer.text,
        cited=len(answer.cited),
        not_found=answer.not_found,
        unsupported=answer.unsupported,
        answer_match=bool(gold) and answer_matches(gold, answer.text),
        generation_ms=answer.generation_ms,
        **verdict,
    )


def summarize(results: list[AnswerResult]) -> dict[str, float]:
    gold = [r for r in results if r.kind == "gold"]
    oos = [r for r in results if r.kind == "out_of_scope"]
    n = len(gold) or 1

    def share(rows, pred):
        return sum(1 for r in rows if pred(r)) / (len(rows) or 1)

    return {
        "n_gold": len(gold),
        "correct": share(gold, lambda r: r.correctness == "correct"),
        "partial": share(gold, lambda r: r.correctness == "partial"),
        "wrong": share(gold, lambda r: r.correctness == "wrong"),
        "not_found": share(gold, lambda r: r.not_found),
        "answer_match": sum(r.answer_match for r in gold) / n,
        "faithful": share(gold, lambda r: r.faithful),
        "uncited": share(gold, lambda r: r.unsupported),
        "n_out_of_scope": len(oos),
        "abstained_out_of_scope": share(oos, lambda r: r.not_found),
    }
