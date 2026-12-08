"""FAISS vector index over chunks, persisted as index.faiss + chunks.jsonl + meta.json."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import faiss
import numpy as np

from ragqa.embeddings import Embedder
from ragqa.ingest import Chunk


class IndexMismatchError(RuntimeError):
    """The index on disk was built with a different embedding model."""


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class VectorIndex:
    def __init__(self, index: faiss.Index, chunks: list[Chunk], meta: dict) -> None:
        if index.ntotal != len(chunks):
            raise ValueError(f"index has {index.ntotal} vectors but {len(chunks)} chunks")
        self.index = index
        self.chunks = chunks
        self.meta = meta

    @classmethod
    def build(
        cls,
        chunks: Sequence[Chunk],
        embedder: Embedder,
        batch_size: int = 256,
        progress: Callable[[int, int], None] | None = None,
        extra_meta: dict | None = None,
    ) -> VectorIndex:
        if not chunks:
            raise ValueError("no chunks to index")
        parts = []
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            parts.append(embedder.embed([c.index_text() for c in batch]))
            if progress:
                progress(min(start + batch_size, len(chunks)), len(chunks))
        vectors = np.vstack(parts).astype(np.float32)
        index = faiss.IndexFlatIP(vectors.shape[1])  # vectors are normalised: IP == cosine
        index.add(vectors)
        meta = {
            "embedder": embedder.name,
            "dim": int(vectors.shape[1]),
            "num_chunks": len(chunks),
            "num_docs": len({c.doc_id for c in chunks}),
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            **(extra_meta or {}),
        }
        return cls(index, list(chunks), meta)

    @classmethod
    def from_arrays(cls, vectors: np.ndarray, chunks: list[Chunk], meta: dict) -> VectorIndex:
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return cls(index, chunks, {**meta, "dim": int(vectors.shape[1])})

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(directory / "index.faiss"))
        with (directory / "chunks.jsonl").open("w") as f:
            for c in self.chunks:
                f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
        (directory / "meta.json").write_text(json.dumps(self.meta, indent=2) + "\n")

    @classmethod
    def load(cls, directory: Path, embedder: Embedder | None = None) -> VectorIndex:
        if not (directory / "index.faiss").exists():
            raise FileNotFoundError(f"No index in {directory}. Run `ragqa ingest` first.")
        meta = json.loads((directory / "meta.json").read_text())
        if embedder is not None and meta["embedder"] != embedder.name:
            raise IndexMismatchError(
                f"Index was built with {meta['embedder']!r} but the current embedder is "
                f"{embedder.name!r}. Re-run `ragqa ingest` or change EMBED_PROVIDER."
            )
        index = faiss.read_index(str(directory / "index.faiss"))
        with (directory / "chunks.jsonl").open() as f:
            chunks = [Chunk.from_dict(json.loads(line)) for line in f]
        return cls(index, chunks, meta)

    def search(
        self, query_vector: np.ndarray, k: int = 5, allowed: np.ndarray | None = None
    ) -> list[Hit]:
        """Exact top-k by cosine; `allowed` restricts the search to a boolean mask of chunks."""
        q = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
        if allowed is None:
            k = min(k, len(self.chunks))
            scores, ids = self.index.search(q, k)
        else:
            allowed_ids = np.flatnonzero(allowed).astype(np.int64)
            k = min(k, len(allowed_ids))
            if k == 0:
                return []
            params = faiss.SearchParameters(sel=faiss.IDSelectorBatch(allowed_ids))
            scores, ids = self.index.search(q, k, params=params)
        return [
            Hit(self.chunks[i], float(s)) for s, i in zip(scores[0], ids[0], strict=True) if i >= 0
        ]
