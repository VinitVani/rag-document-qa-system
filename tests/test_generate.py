from ragqa.generate import (
    NOT_FOUND,
    QAPipeline,
    build_messages,
    is_not_found,
    parse_citations,
)
from ragqa.index import Hit
from ragqa.ingest import Chunk
from ragqa.llm import LLM


def chunk(cid, text, period="Q2 FY27"):
    return Chunk(
        cid, "wipro-q2", "Press release", "press_release", period, 3, "3", text, company="Wipro"
    )


HITS = [
    Hit(chunk("a", "IT services revenue was $2,611.3 million."), 0.9),
    Hit(chunk("b", "Operating margin was 17.2%."), 0.8),
]


class ScriptedLLM(LLM):
    name = "scripted"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls = []

    def complete(self, messages, *, max_tokens=2048):
        self.calls.append(messages)
        return self.reply


class FixedRetriever:
    def __init__(self, hits):
        self.hits = hits

    def retrieve(self, query, k=5, allowed=None):
        return self.hits[:k]


def test_prompt_numbers_sources_with_citations():
    msgs = build_messages("What was revenue?", HITS)
    assert msgs[0].role == "system" and NOT_FOUND in msgs[0].content
    user = msgs[1].content
    assert "[1] Wipro: Press release (Q2 FY27), p. 3\nIT services revenue" in user
    assert "[2] Wipro" in user
    assert user.rstrip().endswith("Question: What was revenue?")


def test_parse_citations():
    text = "Revenue was $2,611.3 million [1]. Margin was 17.2% [2][1]. See [3, 2] and [7]."
    assert parse_citations(text, 3) == ([1, 2, 3], [7])
    assert parse_citations("no citations here", 3) == ([], [])
    assert parse_citations("years [2024] are not sources", 3) == ([], [2024])


def test_not_found_detection():
    assert is_not_found(NOT_FOUND)
    assert is_not_found("I could not find this in the documents")
    assert not is_not_found("Revenue was $2,611.3 million [1].")


def test_pipeline_answer():
    llm = ScriptedLLM("IT services revenue was $2,611.3 million in Q2 FY27 [1]. Also [9].")
    answer = QAPipeline(FixedRetriever(HITS), llm, k=2).ask("Wipro IT services revenue Q2 FY27?")
    assert answer.cited == [1]
    assert answer.invalid_citations == [9]
    assert [h.chunk.chunk_id for _, h in answer.cited_hits()] == ["a"]
    assert not answer.not_found and not answer.unsupported
    assert answer.filters == "off"
    assert len(llm.calls) == 1


def test_pipeline_flags_unsupported_and_not_found():
    answer = QAPipeline(FixedRetriever(HITS), ScriptedLLM("Revenue grew.")).ask("q")
    assert answer.unsupported
    answer = QAPipeline(FixedRetriever(HITS), ScriptedLLM(NOT_FOUND)).ask("q")
    assert answer.not_found and not answer.unsupported


def test_pipeline_without_hits_skips_llm():
    llm = ScriptedLLM("should not be called")
    answer = QAPipeline(FixedRetriever([]), llm).ask("q")
    assert answer.not_found and llm.calls == []


def test_off_period_fallback_is_flagged_to_the_model():
    class Fallback(FixedRetriever):
        last_filters = None
        last_fallback = True

    llm = ScriptedLLM(NOT_FOUND)
    answer = QAPipeline(Fallback(HITS), llm).ask("Wipro revenue in Q4 FY27?")
    assert "no matching documents" in answer.filters
    assert "no filings for the company or period" in llm.calls[0][1].content


class SequenceLLM(ScriptedLLM):
    def __init__(self, *replies: str) -> None:
        super().__init__("")
        self.replies = list(replies)

    def complete(self, messages, *, max_tokens=2048):
        self.calls.append(messages)
        return self.replies.pop(0)


def test_conclusion_is_checked_after_calculation():
    draft = "A is 10 [1] and B is 4 [2]; A - B = {{calc: 10 - 4}}, so B is higher."
    fixed = "A is 10 [1] and B is 4 [2]; A - B = 6, so A is higher."
    llm = SequenceLLM(draft, fixed)
    answer = QAPipeline(FixedRetriever(HITS), llm).ask("Which is higher?")
    assert answer.text == fixed
    assert answer.calculations == 1
    assert len(llm.calls) == 2
    assert "A - B = 6, so B is higher." in llm.calls[1][1].content  # sees the result


def test_check_rewrite_that_changes_figures_is_rejected():
    draft = "A is 10 [1] and B is 4 [2]; A - B = {{calc: 10 - 4}}."
    llm = SequenceLLM(draft, "A is 12 [1] and B is 4 [2]; A - B = 8.")
    answer = QAPipeline(FixedRetriever(HITS), llm).ask("q")
    assert answer.text == "A is 10 [1] and B is 4 [2]; A - B = 6."


def test_no_check_without_calculation():
    llm = SequenceLLM("Revenue was $2,611.3 million [1].")
    QAPipeline(FixedRetriever(HITS), llm).ask("q")
    assert len(llm.calls) == 1
