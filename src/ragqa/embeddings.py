"""Text embeddings: OpenAI, local sentence-transformers, Ollama, or a deterministic mock.

Every embedder returns float32 arrays of shape (n, dim) with L2-normalised rows, so
inner product equals cosine similarity (what the FAISS IndexFlatIP index expects).
"""

from __future__ import annotations

import hashlib
import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any

import httpx
import numpy as np

from ragqa.config import Settings, get_settings
from ragqa.llm import LLMError


def _normalize(vectors: np.ndarray) -> np.ndarray:
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


class Embedder(ABC):
    name: str

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Embed documents/chunks."""

    def embed_query(self, text: str) -> np.ndarray:
        """Embed a search query. Override when the model wants a query prefix."""
        return self.embed([text])[0]


class MockEmbedder(Embedder):
    """Hashed bag-of-words. Offline and deterministic; shared words give similar vectors."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim
        self.name = f"mock:hash-{dim}"

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            for token in re.findall(r"[a-z0-9]+", text.lower()):
                h = int.from_bytes(hashlib.md5(token.encode()).digest()[:4], "little")
                out[i, h % self.dim] += 1.0
        return _normalize(out)


class OpenAIEmbedder(Embedder):
    BATCH = 256

    def __init__(self, model: str, timeout: float, client: Any | None = None) -> None:
        if client is None:
            import openai

            client = openai.OpenAI(timeout=timeout)
        self._client = client
        self.model = model
        self.name = f"openai:{model}"

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        import openai

        rows: list[list[float]] = []
        try:
            for start in range(0, len(texts), self.BATCH):
                resp = self._client.embeddings.create(
                    model=self.model, input=list(texts[start : start + self.BATCH])
                )
                rows.extend(d.embedding for d in sorted(resp.data, key=lambda d: d.index))
        except openai.OpenAIError as e:
            raise LLMError(f"OpenAI embedding request failed: {e}") from e
        return _normalize(np.array(rows)) if rows else np.zeros((0, 0), dtype=np.float32)


class LocalEmbedder(Embedder):
    """sentence-transformers model on this machine (default: BAAI/bge-small-en-v1.5)."""

    BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(self, model: str) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise LLMError(
                "Local embeddings need the 'local' extra: `uv sync --extra local`."
            ) from e
        self._model = SentenceTransformer(model)
        self.model = model
        self.name = f"local:{model}"

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        vecs = self._model.encode(list(texts), batch_size=64, normalize_embeddings=True)
        return np.asarray(vecs, dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        prefix = self.BGE_QUERY_PREFIX if "bge" in self.model.lower() else ""
        return self.embed([prefix + text])[0]


class OllamaEmbedder(Embedder):
    def __init__(
        self, model: str, base_url: str, timeout: float, client: httpx.Client | None = None
    ) -> None:
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)
        self.model = model
        self.name = f"ollama:{model}"

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        try:
            resp = self._client.post("/api/embed", json={"model": self.model, "input": list(texts)})
            resp.raise_for_status()
        except httpx.ConnectError as e:
            raise LLMError(
                "Cannot reach Ollama. Start it with `ollama serve` "
                f"and pull the model with `ollama pull {self.model}`."
            ) from e
        except httpx.HTTPError as e:
            raise LLMError(f"Ollama embedding request failed: {e}") from e
        return _normalize(np.array(resp.json()["embeddings"]))


def get_embedder(settings: Settings | None = None) -> Embedder:
    s = settings or get_settings()
    match s.embed_provider:
        case "mock":
            return MockEmbedder()
        case "openai":
            return OpenAIEmbedder(s.openai_embed_model, s.request_timeout)
        case "local":
            return LocalEmbedder(s.local_embed_model)
        case "ollama":
            return OllamaEmbedder(s.ollama_embed_model, s.ollama_base_url, s.request_timeout)
    raise ValueError(f"Unknown embedding provider: {s.embed_provider}")
