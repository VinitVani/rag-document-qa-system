"""Draw a stratified sample of chunks to write gold questions from.

Usage: uv run python eval/sample_candidates.py [--n 170] [--seed 7]

The corpus is lopsided (Wipro annual reports alone are 28% of chunks), so a uniform draw
would test little else. Instead: half the candidates per company, split across document
types in proportion to the square root of their chunk counts, at most one chunk per
document, spread across years by drawing documents rather than chunks. Boilerplate that
repeats across filings (safe-harbour text, "About Wipro") and chunks without a concrete
fact are skipped.

Writes eval/candidates.jsonl. Each candidate gets a split: "dev" (about a quarter, for
tuning) or "test" (held out), assigned by document so a document is never in both.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "index" / "chunks.jsonl"
OUT = ROOT / "eval" / "candidates.jsonl"

BOILERPLATE = re.compile(
    r"forward[- ]looking statements|safe harbou?r|about wipro|about hcl|"
    r"this page (is )?intentionally|table of contents|registered office|"
    r"www\.wipro\.com|www\.hcltech\.com|investor relations contact",
    re.I,
)
FACT = re.compile(r"\d[\d,]*\.?\d*\s*%|\d{1,3}(,\d{2,3})+|\b\d{3,}\b|\$\s?\d|₹|rs\.?\s?\d", re.I)


def fingerprint(text: str) -> str:
    return hashlib.md5(re.sub(r"\W+", "", text.lower())[:300].encode()).hexdigest()


def usable(chunk: dict, repeats: Counter) -> bool:
    text = chunk["text"]
    if len(text) < 500 or BOILERPLATE.search(text):
        return False
    if repeats[fingerprint(text)] > 1:  # same passage in several filings
        return False
    if chunk["doc_type"] == "earnings_call":
        return len(FACT.findall(text)) >= 1
    return len(FACT.findall(text)) >= 3


def split_for(doc_id: str) -> str:
    return "dev" if int(hashlib.sha1(doc_id.encode()).hexdigest(), 16) % 4 == 0 else "test"


def allocate(counts: dict[str, int], total: int) -> dict[str, int]:
    weights = {k: math.sqrt(v) for k, v in counts.items()}
    z = sum(weights.values())
    alloc = {k: max(1, round(total * w / z)) for k, w in weights.items()}
    while sum(alloc.values()) > total:  # rounding drift
        alloc[max(alloc, key=alloc.get)] -= 1
    while sum(alloc.values()) < total:
        alloc[max(weights, key=lambda k: weights[k] / alloc[k])] += 1
    return alloc


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=170)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    chunks = [json.loads(line) for line in CHUNKS.open()]
    repeats = Counter(fingerprint(c["text"]) for c in chunks)
    # company -> doc_type -> doc_id -> usable chunks
    pool: dict[str, dict[str, dict[str, list[dict]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list))
    )
    type_counts: dict[str, Counter] = defaultdict(Counter)
    for c in chunks:
        if c["doc_type"] == "other":
            continue
        type_counts[c["company"]][c["doc_type"]] += 1
        if usable(c, repeats):
            pool[c["company"]][c["doc_type"]][c["doc_id"]].append(c)

    picked: list[dict] = []
    for company in sorted(pool):
        counts = {t: n for t, n in type_counts[company].items() if pool[company][t]}
        for doc_type, k in sorted(allocate(counts, args.n // 2).items()):
            docs = sorted(pool[company][doc_type])
            rng.shuffle(docs)
            for doc_id in docs[:k]:
                chunk = rng.choice(pool[company][doc_type][doc_id])
                picked.append({**chunk, "split": split_for(doc_id)})

    rng.shuffle(picked)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w") as f:
        for c in picked:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"{len(picked)} candidates -> {OUT.relative_to(ROOT)}")
    for key in ("company", "doc_type", "split"):
        print(f"  {key}: {dict(Counter(c[key] for c in picked).most_common())}")
    print(f"  fiscal_year: {dict(sorted(Counter(c['fiscal_year'] for c in picked).items()))}")


if __name__ == "__main__":
    main()
