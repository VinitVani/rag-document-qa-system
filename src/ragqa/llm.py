"""Provider-agnostic chat completion: OpenAI, Anthropic, Ollama, or a deterministic mock."""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from ragqa.config import Settings, get_settings

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


class LLMError(RuntimeError):
    """A provider failed, refused, or is unreachable."""


def split_system(messages: Sequence[Message]) -> tuple[str | None, list[Message]]:
    """Separate system messages (joined) from the conversation turns."""
    system = [m.content for m in messages if m.role == "system"]
    rest = [m for m in messages if m.role != "system"]
    return ("\n\n".join(system) if system else None), rest


class LLM(ABC):
    name: str

    @abstractmethod
    def complete(self, messages: Sequence[Message], *, max_tokens: int = 2048) -> str:
        """Return the model's text reply."""


class MockLLM(LLM):
    """Deterministic, offline. Records every call so tests can inspect prompts."""

    name = "mock"

    def __init__(self) -> None:
        self.calls: list[list[Message]] = []

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 2048) -> str:
        self.calls.append(list(messages))
        last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
        digest = hashlib.sha256(last_user.encode()).hexdigest()[:8]
        return f"[mock answer {digest}] {last_user[:200]}"


class OpenAILLM(LLM):
    def __init__(self, model: str, timeout: float, client: Any | None = None) -> None:
        if client is None:
            import openai

            client = openai.OpenAI(timeout=timeout)
        self._client = client
        self.model = model
        self.name = f"openai:{model}"
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0}

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 2048) -> str:
        import openai

        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": m.role, "content": m.content} for m in messages],
                temperature=0,
                max_completion_tokens=max_tokens,
            )
        except openai.OpenAIError as e:
            raise LLMError(f"OpenAI request failed: {e}") from e
        if getattr(resp, "usage", None):
            self.usage["input_tokens"] += resp.usage.prompt_tokens or 0
            self.usage["output_tokens"] += resp.usage.completion_tokens or 0
        self.usage["calls"] += 1
        return resp.choices[0].message.content or ""


class AnthropicLLM(LLM):
    FALLBACK_BETA = "server-side-fallback-2026-07-01"

    def __init__(
        self,
        model: str,
        effort: str,
        fallbacks: str,
        timeout: float,
        client: Any | None = None,
    ) -> None:
        if client is None:
            import anthropic

            client = anthropic.Anthropic(timeout=timeout)
        self._client = client
        self.model = model
        self.effort = effort
        self.fallbacks = fallbacks
        self.name = f"anthropic:{model}"

    def build_request(self, messages: Sequence[Message], max_tokens: int) -> dict[str, Any]:
        system, turns = split_system(messages)
        req: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in turns],
            "output_config": {"effort": self.effort},
        }
        if system:
            req["system"] = system
        if self.fallbacks != "off":
            req["betas"] = [self.FALLBACK_BETA]
            req["fallbacks"] = self.fallbacks
        return req

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 2048) -> str:
        import anthropic

        req = self.build_request(messages, max_tokens)
        try:
            if "betas" in req:
                resp = self._client.beta.messages.create(**req)
            else:
                resp = self._client.messages.create(**req)
        except anthropic.APIError as e:
            raise LLMError(f"Anthropic request failed: {e}") from e

        if resp.stop_reason == "refusal":
            details = getattr(resp, "stop_details", None)
            category = getattr(details, "category", None) if details else None
            raise LLMError(f"Anthropic model declined the request (category={category})")
        return "".join(b.text for b in resp.content if b.type == "text")


class OllamaLLM(LLM):
    def __init__(
        self,
        model: str,
        base_url: str,
        timeout: float,
        client: httpx.Client | None = None,
        num_ctx: int = 8192,
    ) -> None:
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)
        self.model = model
        self.num_ctx = num_ctx  # Ollama defaults to 2048 tokens, too small for RAG prompts
        self.name = f"ollama:{model}"

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 2048) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "options": {"temperature": 0, "num_predict": max_tokens, "num_ctx": self.num_ctx},
        }
        try:
            resp = self._client.post("/api/chat", json=payload)
            resp.raise_for_status()
        except httpx.ConnectError as e:
            raise LLMError(
                "Cannot reach Ollama. Start it with `ollama serve` "
                f"and pull the model with `ollama pull {self.model}`."
            ) from e
        except httpx.HTTPError as e:
            raise LLMError(f"Ollama request failed: {e}") from e
        return resp.json()["message"]["content"]


def get_llm(settings: Settings | None = None) -> LLM:
    s = settings or get_settings()
    match s.llm_provider:
        case "mock":
            return MockLLM()
        case "openai":
            return OpenAILLM(s.openai_model, s.request_timeout)
        case "anthropic":
            return AnthropicLLM(
                s.anthropic_model, s.anthropic_effort, s.anthropic_fallbacks, s.request_timeout
            )
        case "ollama":
            return OllamaLLM(
                s.ollama_model, s.ollama_base_url, s.request_timeout, num_ctx=s.ollama_num_ctx
            )
    raise ValueError(f"Unknown LLM provider: {s.llm_provider}")
