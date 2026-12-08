from types import SimpleNamespace

import httpx
import numpy as np

from ragqa.config import Settings
from ragqa.embeddings import MockEmbedder, OllamaEmbedder, OpenAIEmbedder, get_embedder


def test_mock_shape_and_normalised():
    vecs = MockEmbedder(dim=64).embed(["the cat sat", "dogs bark loudly", ""])
    assert vecs.shape == (3, 64)
    assert vecs.dtype == np.float32
    assert np.allclose(np.linalg.norm(vecs[:2], axis=1), 1.0)
    assert np.allclose(vecs[2], 0.0)  # empty text stays a zero vector, no NaNs


def test_mock_is_deterministic_and_semantic_enough():
    emb = MockEmbedder()
    q = emb.embed_query("termination clause of the contract")
    docs = emb.embed(["the contract termination clause says", "photosynthesis in plants"])
    assert np.array_equal(q, emb.embed_query("termination clause of the contract"))
    sims = docs @ q
    assert sims[0] > sims[1]


def test_factory_returns_mock():
    assert isinstance(get_embedder(Settings()), MockEmbedder)


def test_openai_batches_and_keeps_order(monkeypatch):
    monkeypatch.setattr(OpenAIEmbedder, "BATCH", 2)
    calls = []

    def create(model, input):
        calls.append(input)
        # Return out of order to check we sort by index.
        data = [
            SimpleNamespace(index=i, embedding=[float(len(t)), 1.0]) for i, t in enumerate(input)
        ]
        return SimpleNamespace(data=list(reversed(data)))

    client = SimpleNamespace(embeddings=SimpleNamespace(create=create))
    vecs = OpenAIEmbedder("text-embedding-3-small", 30, client=client).embed(["a", "bbb", "cc"])
    assert len(calls) == 2
    assert vecs.shape == (3, 2)
    raw_first = np.array([1.0, 1.0]) / np.sqrt(2)
    assert np.allclose(vecs[0], raw_first)


def test_ollama_embed():
    def handler(request):
        assert request.url.path == "/api/embed"
        return httpx.Response(200, json={"embeddings": [[3.0, 4.0], [0.0, 2.0]]})

    client = httpx.Client(base_url="http://ollama", transport=httpx.MockTransport(handler))
    vecs = OllamaEmbedder("nomic-embed-text", "http://ollama", 30, client=client).embed(["a", "b"])
    assert np.allclose(vecs, [[0.6, 0.8], [0.0, 1.0]])
