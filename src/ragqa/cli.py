"""Command-line entry point: `ragqa ...`."""

from __future__ import annotations

import json
import os
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import typer

from ragqa.build import build_index
from ragqa.config import get_settings
from ragqa.embeddings import get_embedder
from ragqa.filters import parse_filters
from ragqa.generate import QAPipeline
from ragqa.index import IndexMismatchError, VectorIndex
from ragqa.ingest import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, discover
from ragqa.llm import LLMError, Message, get_llm
from ragqa.retrieve import MODES, Retrievers

app = typer.Typer(help="RAG-based document Q&A.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """RAG-based document Q&A."""


@app.command()
def doctor() -> None:
    """Show the active configuration and check that both providers respond."""
    s = get_settings()
    typer.echo(f"LLM provider:       {s.llm_provider}")
    typer.echo(f"Embedding provider: {s.embed_provider}")
    ok = True

    try:
        llm = get_llm(s)
        reply = llm.complete([Message("user", "Reply with exactly: OK")], max_tokens=1024)
        typer.echo(f"[ok]   LLM {llm.name} replied: {reply.strip()[:60]!r}")
    except (LLMError, ValueError) as e:
        ok = False
        typer.echo(f"[fail] LLM: {e}", err=True)

    try:
        emb = get_embedder(s)
        vec = emb.embed(["hello world"])
        typer.echo(f"[ok]   Embedder {emb.name} returned dim={vec.shape[1]}")
    except (LLMError, ValueError) as e:
        ok = False
        typer.echo(f"[fail] Embedder: {e}", err=True)

    raise typer.Exit(code=0 if ok else 1)


@app.command()
def ingest(
    pdf_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Folder of PDFs"),
    manifest: Path = typer.Option(Path("data/manifest.json"), help="Optional document metadata"),
    index_dir: Path | None = typer.Option(None, help="Where to write the index"),
    chunk_size: int = typer.Option(DEFAULT_CHUNK_SIZE, help="Max characters per chunk"),
    chunk_overlap: int = typer.Option(DEFAULT_CHUNK_OVERLAP, help="Characters of overlap"),
    workers: int = typer.Option(
        max(1, (os.cpu_count() or 2) - 1), help="PDF-parsing processes (1 = no multiprocessing)"
    ),
) -> None:
    """Parse, chunk and embed every PDF under PDF_DIR; save a FAISS index.

    Resumable: finished documents are cached under <index-dir>/cache/.
    """
    s = get_settings()
    out = index_dir or s.index_dir
    try:
        docs = discover(pdf_dir, manifest)
        embedder = get_embedder(s)
        typer.echo(f"Embedding with {embedder.name}")
        index, report = build_index(
            docs, embedder, out / "cache", chunk_size, chunk_overlap, workers, log=typer.echo
        )
    except (FileNotFoundError, LLMError, ValueError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from e

    index.save(out)
    by_company = Counter(c.company or "(unknown)" for c in index.chunks)
    typer.echo(
        f"\nIndexed {report.chunks:,} chunks from {index.meta['num_docs']} documents "
        f"({index.meta['dim']}-d) in {report.seconds / 60:.1f} min -> {out}/"
    )
    typer.echo("  by company: " + ", ".join(f"{k} {v:,}" for k, v in by_company.most_common()))
    if report.empty:
        typer.echo(f"  {len(report.empty)} documents had no extractable text (scanned?)")
    if report.failed:
        typer.echo(f"  {len(report.failed)} documents failed to parse:")
        for doc_id, err in sorted(report.failed.items()):
            typer.echo(f"    {doc_id}: {err[:120]}")
    (out / "build_report.json").write_text(json.dumps(asdict(report), indent=1) + "\n")


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    k: int = typer.Option(5, "-k", help="Number of results"),
    mode: str = typer.Option("dense", help=f"Retrieval mode: {', '.join(MODES)}"),
    filters: bool = typer.Option(
        False, "--filters", help="Restrict to the company/period named in the query"
    ),
    index_dir: Path | None = typer.Option(None, help="Index folder"),
) -> None:
    """Search the index and show the top-k chunks (retrieval only, no LLM)."""
    s = get_settings()
    directory = index_dir or s.index_dir
    try:
        embedder = get_embedder(s)
        index = VectorIndex.load(directory, embedder)
        retriever = Retrievers(index, embedder, directory, log=typer.echo).get(mode, filters)  # type: ignore[arg-type]
    except (FileNotFoundError, IndexMismatchError, LLMError, ValueError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from e

    hits = retriever.retrieve(query, k)
    if filters:
        typer.echo(f"Filters from query: {parse_filters(query).describe()}")
    for rank, hit in enumerate(hits, 1):
        c = hit.chunk
        preview = c.text[:300].replace("\n", " ")
        typer.echo(f"\n#{rank}  score={hit.score:.3f}  [{c.citation()}]  ({c.chunk_id})")
        typer.echo(f"    {preview}{'...' if len(c.text) > 300 else ''}")


@app.command()
def ask(
    question: str = typer.Argument(..., help="Question to answer"),
    k: int = typer.Option(6, "-k", help="Passages given to the LLM"),
    mode: str = typer.Option("hybrid+rerank", help=f"Retrieval mode: {', '.join(MODES)}"),
    filters: bool = typer.Option(
        True, "--filters/--no-filters", help="Restrict to the company/period named"
    ),
    decompose: bool = typer.Option(
        True, "--decompose/--no-decompose", help="Split comparisons and ratios into sub-searches"
    ),
    show_sources: bool = typer.Option(False, "--sources", help="Print every retrieved passage"),
    index_dir: Path | None = typer.Option(None, help="Index folder"),
) -> None:
    """Answer a question from the documents, citing the passages used."""
    s = get_settings()
    directory = index_dir or s.index_dir
    try:
        embedder = get_embedder(s)
        index = VectorIndex.load(directory, embedder)
        retriever = Retrievers(index, embedder, directory, log=typer.echo).get(mode, filters)  # type: ignore[arg-type]
        llm = get_llm(s)
        answer = QAPipeline(retriever, llm, k=k, planner=llm if decompose else None).ask(question)
    except (FileNotFoundError, IndexMismatchError, LLMError, ValueError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from e

    if answer.sub_queries:
        typer.echo("Searched for:\n" + "\n".join(f"  - {q}" for q in answer.sub_queries))
    typer.echo(f"\n{answer.text}\n")
    if answer.cited:
        typer.echo("Sources:")
        for n, hit in answer.cited_hits():
            typer.echo(f"  [{n}] {hit.chunk.citation()}")
    if answer.invalid_citations:
        typer.echo(f"  (ignored citations to missing sources: {answer.invalid_citations})")
    if answer.unsupported:
        typer.echo("  Warning: the answer cites no source; treat it as unverified.")
    if show_sources:
        typer.echo("\nRetrieved passages:")
        for n, hit in enumerate(answer.hits, 1):
            mark = "*" if n in answer.cited else " "
            typer.echo(f"{mark}[{n}] {hit.chunk.citation()}  ({hit.chunk.chunk_id})")
            typer.echo("      " + hit.chunk.text[:300].replace("\n", " "))
    typer.echo(
        f"\n{answer.model} | {mode}, filters: {answer.filters} | "
        f"retrieval {answer.retrieval_ms:.0f} ms, generation {answer.generation_ms / 1000:.1f} s"
    )


if __name__ == "__main__":
    app()
