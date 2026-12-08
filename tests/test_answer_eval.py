import pytest

from ragqa.answer_eval import answer_matches, grade, judge_messages, parse_verdict, summarize
from ragqa.generate import NOT_FOUND, Answer
from ragqa.index import Hit
from ragqa.ingest import Chunk
from ragqa.llm import LLM

HIT = Hit(
    Chunk(
        "a",
        "d",
        "Investor release",
        "press_release",
        "Q4 FY26",
        5,
        "5",
        "Net Income for the year came in at ₹17,361 Crores.",
        company="HCLTech",
    ),
    1.0,
)


def answer(text, cited=(1,), not_found=False):
    return Answer("q", text, [HIT], cited=list(cited), not_found=not_found)


class Judge(LLM):
    name = "judge"

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def complete(self, messages, *, max_tokens=2048):
        self.calls.append(messages)
        return self.reply


@pytest.mark.parametrize(
    ("gold", "text", "expected"),
    [
        ("17,361", "Net income was ₹17,361 crore [1].", True),
        ("₹17,361 Crores", "It was 17361 crore.", True),
        ("$2.25 billion", "Gross cash was $2.25 billion.", True),
        ("0.8% and 0.7%", "IT Products were 0.8% in FY22 and 0.7% in FY23.", True),
        ("0.8% and 0.7%", "IT Products were 0.8% in FY22.", False),
        ("17,361", "Net income was ₹16,642 crore.", False),
        (
            "Costa Rica, Morocco and Hungary",
            "It expanded to costa rica, morocco and hungary.",
            True,
        ),
        ("ChargePoint", "It partnered with Tesla.", False),
    ],
)
def test_answer_matches(gold, text, expected):
    assert answer_matches(gold, text) is expected


def test_parse_verdict_tolerates_wrapping():
    v = parse_verdict('```json\n{"correctness": "Correct", "faithful": true, "reason": "ok"}\n```')
    assert v == {"correctness": "correct", "faithful": True, "reason": "ok"}
    assert parse_verdict("no json here")["correctness"] == "unparsed"
    assert parse_verdict('{"correctness": "maybe"}')["correctness"] == "unparsed"


def test_judge_sees_gold_answer_and_cited_passages():
    msgs = judge_messages("What was FY26 net income?", "17,361", answer("₹17,361 crore [1]"))
    user = msgs[1].content
    assert "Reference answer: 17,361" in user
    assert "[1] HCLTech: Investor release (Q4 FY26), p. 5" in user
    assert "₹17,361 Crores" in user


def test_grade_uses_judge_for_gold_questions():
    judge = Judge('{"correctness": "correct", "faithful": true, "reason": "same figure"}')
    r = grade("q1", "What was FY26 net income?", "17,361", answer("₹17,361 crore [1]."), judge)
    assert (r.kind, r.correctness, r.faithful, r.answer_match) == ("gold", "correct", True, True)
    assert len(judge.calls) == 1


def test_grade_abstentions_skip_the_judge():
    judge = Judge("unused")
    r = grade("q1", "q", "17,361", answer(NOT_FOUND, cited=(), not_found=True), judge)
    assert r.correctness == "not_found" and judge.calls == []
    oos_ok = grade("oos-1", "Infosys revenue?", "", answer(NOT_FOUND, (), True), judge)
    oos_bad = grade("oos-2", "Infosys revenue?", "", answer("It was $19bn [1]."), judge)
    assert oos_ok.kind == "out_of_scope" and oos_ok.not_found
    assert oos_bad.correctness == "wrong" and not oos_bad.faithful
    assert judge.calls == []


def test_summarize():
    judge = Judge('{"correctness": "wrong", "faithful": false, "reason": "x"}')
    results = [
        grade(
            "a",
            "q",
            "17,361",
            answer("₹17,361 crore [1]."),
            Judge('{"correctness":"correct","faithful":true}'),
        ),
        grade("b", "q", "17,361", answer("₹16,642 crore [1]."), judge),
        grade("c", "q", "", answer(NOT_FOUND, (), True), judge),
        grade("d", "q", "", answer("Paris."), judge),
    ]
    m = summarize(results)
    assert m["n_gold"] == 2 and m["correct"] == 0.5 and m["wrong"] == 0.5
    assert m["answer_match"] == 0.5 and m["faithful"] == 0.5
    assert m["n_out_of_scope"] == 2 and m["abstained_out_of_scope"] == 0.5
