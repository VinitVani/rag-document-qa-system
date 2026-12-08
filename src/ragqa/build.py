"""Index a large PDF collection: parallel parsing, per-document cache, one FAISS index.

PDFs are parsed in worker processes while the main process embeds (the embedding model
lives on the GPU/MPS there). Each finished document is cached as
<cache>/<doc_id>.npz (chunks + float16 vectors), so an interrupted run resumes where it
stopped and adding new filings only embeds the new ones. The cache folder name encodes
the embedder and chunking settings, so changing either never reuses stale vectors.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from ragqa.embeddings import Embedder
from ragqa.index import VectorIndex
from ragqa.ingest import Chunk, DocMeta, chunk_document

# Bump when cleaning/chunking/index_text changes, to invalidate old caches.
PIPELINE_VERSION = 2


@dataclass
class BuildReport:
    docs: int = 0
    cached: int = 0
    processed: int = 0
    empty: list[str] = field(default_factory=list)  # no extractable text (likely scanned)
    failed: dict[str, str] = field(default_factory=dict)
    chunks: int = 0
    seconds: float = 0.0


def cache_dir_for(root: Path, embedder: Embedder, chunk_size: int, chunk_overlap: int) -> Path:
    key = f"{embedder.name}|{chunk_size}|{chunk_overlap}|v{PIPELINE_VERSION}"
    slug = re.sub(r"[^a-z0-9]+", "-", embedder.name.lower()).strip("-")
    return root / f"{slug}-{hashlib.sha1(key.encode()).hexdigest()[:8]}"


def _save(path: Path, chunks: list[Chunk], vectors: np.ndarray) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    payload = json.dumps([c.to_dict() for c in chunks], ensure_ascii=False)
    np.savez_compressed(tmp, vectors=vectors.astype(np.float16), chunks=np.array(payload))
    tmp.rename(path)


def _load(path: Path) -> tuple[list[Chunk], np.ndarray]:
    with np.load(path) as data:
        chunks = [Chunk.from_dict(d) for d in json.loads(str(data["chunks"]))]
        return chunks, data["vectors"].astype(np.float32)


def _embed(embedder: Embedder, chunks: list[Chunk], batch: int = 256) -> np.ndarray:
    parts = [
        embedder.embed([c.index_text() for c in chunks[i : i + batch]])
        for i in range(0, len(chunks), batch)
    ]
    return np.vstack(parts)


def build_index(
    docs: Sequence[tuple[Path, DocMeta]],
    embedder: Embedder,
    cache_root: Path,
    chunk_size: int,
    chunk_overlap: int,
    workers: int = 4,
    log: Callable[[str], None] = print,
    log_every: int = 25,
) -> tuple[VectorIndex, BuildReport]:
    t0 = time.perf_counter()
    cache = cache_dir_for(cache_root, embedder, chunk_size, chunk_overlap)
    cache.mkdir(parents=True, exist_ok=True)
    report = BuildReport(docs=len(docs))

    todo = [(p, m) for p, m in docs if not (cache / f"{m.doc_id}.npz").exists()]
    report.cached = len(docs) - len(todo)
    log(f"{len(docs)} documents: {report.cached} cached, {len(todo)} to process ({cache.name})")

    def handle(meta: DocMeta, chunks: list[Chunk]) -> None:
        vectors = _embed(embedder, chunks) if chunks else np.zeros((0, 0), dtype=np.float32)
        if not chunks:
            report.empty.append(meta.doc_id)
        _save(cache / f"{meta.doc_id}.npz", chunks, vectors)
        report.processed += 1
        done = report.processed + len(report.failed)
        if done % log_every == 0 or done == len(todo):
            rate = done / (time.perf_counter() - t0)
            eta = (len(todo) - done) / rate if rate else 0
            log(f"  [{done}/{len(todo)}] {rate * 60:.0f} docs/min, ~{eta / 60:.0f} min left")

    if workers <= 1:
        for path, meta in todo:
            try:
                handle(meta, chunk_document(path, meta, chunk_size, chunk_overlap))
            except Exception as e:  # one broken PDF must not stop a 1,000-document build
                report.failed[meta.doc_id] = f"{type(e).__name__}: {e}"
                log(f"  [skip] {meta.doc_id}: {report.failed[meta.doc_id]}")
    else:
        with ProcessPoolExecutor(workers) as pool:
            futures = {
                pool.submit(chunk_document, path, meta, chunk_size, chunk_overlap): meta
                for path, meta in todo
            }
            for fut in as_completed(futures):
                meta = futures[fut]
                try:
                    chunks = fut.result()
                except Exception as e:
                    report.failed[meta.doc_id] = f"{type(e).__name__}: {e}"
                    log(f"  [skip] {meta.doc_id}: {report.failed[meta.doc_id]}")
                    continue
                handle(meta, chunks)

    # Assemble in a stable (sorted doc_id) order so rebuilds give identical indexes.
    all_chunks: list[Chunk] = []
    all_vectors: list[np.ndarray] = []
    for _, meta in sorted(docs, key=lambda d: d[1].doc_id):
        path = cache / f"{meta.doc_id}.npz"
        if not path.exists():
            continue  # failed
        chunks, vectors = _load(path)
        if chunks:
            all_chunks.extend(chunks)
            all_vectors.append(vectors)
    if not all_chunks:
        raise ValueError("no text could be extracted from any document")

    report.chunks = len(all_chunks)
    report.seconds = time.perf_counter() - t0
    meta = {
        "embedder": embedder.name,
        "num_chunks": len(all_chunks),
        "num_docs": len({c.doc_id for c in all_chunks}),
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "pipeline_version": PIPELINE_VERSION,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    return VectorIndex.from_arrays(np.vstack(all_vectors), all_chunks, meta), report
