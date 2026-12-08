"""Download the PDFs listed in data/manifest.json into data/raw/<company>/<doc_id>.pdf.

Usage: uv run python scripts/download_data.py [--force] [--workers 4]

Resumable: files already on disk are skipped. Each download is checked to really be a PDF,
retried on transient errors, and recorded (bytes + SHA-256) in data/raw/checksums.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.json"
RAW = ROOT / "data" / "raw"
USER_AGENT = "ragqa-research/0.1 (document Q&A dataset download)"
RETRIES = 3


def target_path(doc: dict) -> Path:
    return RAW / doc["company"].lower() / f"{doc['id']}.pdf"


def fetch(client: httpx.Client, doc: dict, force: bool) -> tuple[str, str, int]:
    """Returns (doc_id, status, bytes); status is cached | downloaded | an error message."""
    path = target_path(doc)
    if path.exists() and not force:
        return doc["id"], "cached", path.stat().st_size
    last_error = ""
    for attempt in range(RETRIES):
        try:
            resp = client.get(doc["url"])
            if resp.status_code == 404:
                return doc["id"], "error: 404 not found", 0
            resp.raise_for_status()
            if not resp.content.startswith(b"%PDF"):
                return doc["id"], "error: response is not a PDF", 0
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".part")
            tmp.write_bytes(resp.content)
            tmp.rename(path)  # never leave a half-written .pdf behind
            return doc["id"], "downloaded", len(resp.content)
        except httpx.HTTPError as e:
            last_error = str(e) or type(e).__name__
            time.sleep(2**attempt)
    return doc["id"], f"error: {last_error}", 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    parser.add_argument("--workers", type=int, default=4, help="parallel downloads (be polite)")
    args = parser.parse_args()

    docs = json.loads(MANIFEST.read_text())["documents"]
    by_id = {d["id"]: d for d in docs}
    results: dict[str, tuple[str, int]] = {}
    t0 = time.perf_counter()

    with (
        httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=300) as c,
        ThreadPoolExecutor(args.workers) as pool,
    ):
        futures = [pool.submit(fetch, c, d, args.force) for d in docs]
        for i, fut in enumerate(as_completed(futures), 1):
            doc_id, status, size = fut.result()
            results[doc_id] = (status, size)
            if status.startswith("error"):
                print(f"[{i}/{len(docs)}] {doc_id}: {status}", file=sys.stderr)
            elif i % 50 == 0 or i == len(docs):
                total = sum(s for _, s in results.values())
                print(f"[{i}/{len(docs)}] {total / 1e9:.2f} GB, {time.perf_counter() - t0:.0f}s")

    checksums = {}
    for doc_id, (status, _) in sorted(results.items()):
        if status.startswith("error"):
            continue
        data = target_path(by_id[doc_id]).read_bytes()
        checksums[doc_id] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    (RAW / "checksums.json").write_text(json.dumps(checksums, indent=1) + "\n")

    failed = {k: v[0] for k, v in results.items() if v[0].startswith("error")}
    total = sum(v["bytes"] for v in checksums.values())
    print(f"\n{len(checksums)} PDFs on disk, {total / 1e9:.2f} GB; {len(failed)} failed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
