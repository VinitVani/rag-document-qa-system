import pytest

from ragqa.decompose import MAX_QUERIES, is_compound, parse_queries, plan
from ragqa.generate import QAPipeline
from ragqa.index import Hit
from ragqa.ingest import Chunk
from ragqa.llm import LLM


class Scripted(LLM):
    name = "scripted"

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def complete(self, messages, *, max_tokens=2048):
        self.calls.append(messages)
        return self.reply


@pytest.mark.parametrize(
    ("question", "compound"),
    [
        ("Which company had a bigger profit per employee, Wipro or HCLTech?", True),
        ("Compare Wipro's revenue in FY20 and FY26", True),
        ("How did HCLTech's headcount change from FY20 to FY26?", True),
        ("What was Wipro's net income in FY26?", False),
        ("How many leadership positions did HCLTech get, more than 50?", False),
    ],
)
def test_is_compound(question, compound):
    assert is_compound(question) is compound


def test_parse_queries():
    assert parse_queries('```json\n["a", "b", "a"]\n```') == ["a", "b"]
    assert parse_queries("not json") == []
    assert len(parse_queries(str([f"q{i}" for i in range(9)]).replace("'", '"'))) == MAX_QUERIES


def test_plan_skips_simple_questions():
    llm = Scripted('["x"]')
    assert plan("What was Wipro's net income in FY26?", llm) == []
    assert llm.calls == []
    assert plan("Wipro vs HCLTech net income FY26", llm) == ["x"]


def test_pipeline_pools_passages_per_sub_query():
    def chunk(cid):
        return Hit(Chunk(cid, "d", "t", "press_release", "", 1, "1", cid, company="Wipro"), 1.0)

    class ByQuery:
        def __init__(self):
            self.queries = []

        def retrieve(self, query, k=5, allowed=None):
            self.queries.append(query)
            return [chunk(f"{query}-{i}") for i in range(k)] + [chunk("shared")]

    planner = Scripted('["wipro profit", "hcl profit"]')
    retriever = ByQuery()
    answer = QAPipeline(retriever, Scripted("Answer [1]."), planner=planner, per_query_k=2).ask(
        "Wipro vs HCLTech profit?"
    )
    assert retriever.queries == ["wipro profit", "hcl profit"]
    assert answer.sub_queries == ["wipro profit", "hcl profit"]
    assert [h.chunk.chunk_id for h in answer.hits] == [
        "wipro profit-0",
        "hcl profit-0",
        "wipro profit-1",
        "hcl profit-1",
    ]
    assert answer.filters == "per sub-query"
