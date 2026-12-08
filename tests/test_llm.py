from types import SimpleNamespace

import httpx
import pytest

from ragqa.config import Settings
from ragqa.llm import (
    AnthropicLLM,
    LLMError,
    Message,
    MockLLM,
    OllamaLLM,
    OpenAILLM,
    get_llm,
    split_system,
)

CONVO = [
    Message("system", "Be brief."),
    Message("system", "Cite sources."),
    Message("user", "What is RAG?"),
]


def test_split_system_joins_system_messages():
    system, rest = split_system(CONVO)
    assert system == "Be brief.\n\nCite sources."
    assert [m.role for m in rest] == ["user"]


def test_split_system_without_system():
    system, rest = split_system([Message("user", "hi")])
    assert system is None
    assert len(rest) == 1


def test_mock_is_deterministic_and_records_calls():
    llm = MockLLM()
    a = llm.complete(CONVO)
    b = llm.complete(CONVO)
    assert a == b
    assert "What is RAG?" in a
    assert len(llm.calls) == 2


def test_factory_returns_mock():
    assert isinstance(get_llm(Settings()), MockLLM)


# --- Anthropic -------------------------------------------------------------


class FakeAnthropicMessages:
    def __init__(self, response):
        self.response = response
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.response


def _anthropic(response, fallbacks="default"):
    msgs = FakeAnthropicMessages(response)
    client = SimpleNamespace(messages=msgs, beta=SimpleNamespace(messages=msgs))
    return AnthropicLLM("claude-opus-5-5", "medium", fallbacks, 30, client=client), msgs


def _text_response(text, stop_reason="end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason,
        stop_details=None,
        content=[
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=text),
        ],
    )


def test_anthropic_request_shape():
    llm, msgs = _anthropic(_text_response("RAG is retrieval + generation."))
    out = llm.complete(CONVO, max_tokens=500)
    assert out == "RAG is retrieval + generation."  # thinking block ignored
    kw = msgs.kwargs
    assert kw["system"] == "Be brief.\n\nCite sources."
    assert kw["messages"] == [{"role": "user", "content": "What is RAG?"}]
    assert kw["output_config"] == {"effort": "medium"}
    assert kw["fallbacks"] == "default"
    assert kw["betas"] == [AnthropicLLM.FALLBACK_BETA]
    assert "temperature" not in kw  # rejected by current Claude models


def test_anthropic_fallbacks_off_uses_plain_endpoint():
    llm, msgs = _anthropic(_text_response("ok"), fallbacks="off")
    llm.complete([Message("user", "hi")])
    assert "betas" not in msgs.kwargs
    assert "fallbacks" not in msgs.kwargs
    assert "system" not in msgs.kwargs


def test_anthropic_refusal_raises():
    resp = SimpleNamespace(
        stop_reason="refusal",
        stop_details=SimpleNamespace(category="cyber"),
        content=[],
    )
    llm, _ = _anthropic(resp)
    with pytest.raises(LLMError, match="cyber"):
        llm.complete([Message("user", "hi")])


# --- OpenAI ----------------------------------------------------------------


def test_openai_request_shape():
    captured = {}

    def create(**kwargs):
        captured.update(kwargs)
        msg = SimpleNamespace(content="answer")
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    llm = OpenAILLM("gpt-4o-mini", 30, client=client)
    assert llm.complete(CONVO, max_tokens=100) == "answer"
    assert captured["messages"][0] == {"role": "system", "content": "Be brief."}
    assert captured["temperature"] == 0
    assert captured["max_completion_tokens"] == 100


# --- Ollama ----------------------------------------------------------------


def test_ollama_chat():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = request.read()
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "hi!"}})

    client = httpx.Client(base_url="http://ollama", transport=httpx.MockTransport(handler))
    llm = OllamaLLM("qwen2.5:7b", "http://ollama", 30, client=client)
    assert llm.complete(CONVO) == "hi!"
    assert seen["path"] == "/api/chat"
    assert b'"stream":false' in seen["body"].replace(b" ", b"")


def test_ollama_unreachable_gives_helpful_error():
    def handler(request):
        raise httpx.ConnectError("refused", request=request)

    client = httpx.Client(base_url="http://ollama", transport=httpx.MockTransport(handler))
    llm = OllamaLLM("qwen2.5:7b", "http://ollama", 30, client=client)
    with pytest.raises(LLMError, match="ollama serve"):
        llm.complete([Message("user", "hi")])
