"""Validate drafted questions and assemble the gold set.

Usage: uv run python eval/build_gold.py

Reads eval/candidates.jsonl (the sampled chunks) and eval/drafts/questions_*.jsonl (one
drafted question per chunk, written by an LLM from the chunk alone), and writes:

* eval/qa_gold.jsonl - the items that pass every check
* eval/review.md     - every item, kept or rejected, for a human to read through

A draft is rejected when its answer is not copied verbatim from the chunk, when the
question does not name the company, when the answer is too short to be distinctive, or
when the answer string matches so many chunks of that company and period that finding
it says little (see ragqa.evaluate.is_relevant). Rejections listed in
eval/rejections.txt (one item id per line, with an optional "# reason") are applied too,
so a reviewer's decisions survive a rebuild.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ragqa.evaluate import GoldItem, normalize, relevant_ids  # noqa: E402
from ragqa.ingest import Chunk  # noqa: E402

EVAL = ROOT / "eval"
MAX_RELEVANT = 25
COMPANY_WORDS = {"Wipro": r"\bwipro\b", "HCLTech": r"\bhcl"}


def item_id(chunk_id: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", chunk_id.lower()).strip("-")


def check(draft: dict, cand: dict, n_relevant: int) -> str:
    """Return "" if the draft is usable, else why not."""
    if not draft.get("keep"):
        return f"skipped by writer: {draft.get('skip_reason', '')}"
    q, a = draft.get("question", "").strip(), draft.get("answer", "").strip()
    if not q or not a:
        return "empty question or answer"
    if normalize(a) not in normalize(cand["text"]):
        return f"answer {a!r} is not in the chunk"
    if not re.search(COMPANY_WORDS[cand["company"]], q, re.I):
        return "question does not name the company"
    if len(re.sub(r"\W", "", a)) < 3:
        return f"answer {a!r} too short to be distinctive"
    if normalize(a) in normalize(q):
        return "answer appears in the question"
    if n_relevant > MAX_RELEVANT:
        return f"answer matches {n_relevant} chunks: not distinctive"
    return ""


def main() -> None:
    candidates = {c["chunk_id"]: c for c in map(json.loads, (EVAL / "candidates.jsonl").open())}
    drafts = [
        json.loads(line)
        for path in sorted((EVAL / "drafts").glob("questions_*.jsonl"))
        for line in path.open()
        if line.strip()
    ]
    manual = {}
    rej_file = EVAL / "rejections.txt"
    if rej_file.exists():
        for line in rej_file.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                key, _, reason = line.partition("#")
                manual[key.strip()] = f"reviewer: {reason.strip() or 'rejected'}"

    chunks = [Chunk.from_dict(json.loads(line)) for line in (ROOT / "index/chunks.jsonl").open()]
    by_company: dict[str, list[Chunk]] = {}
    for c in chunks:
        by_company.setdefault(c.company, []).append(c)

    kept, review = [], []
    missing = set(candidates) - {d["chunk_id"] for d in drafts}
    for d in drafts:
        cand = candidates.get(d["chunk_id"])
        if cand is None:
            continue
        item = GoldItem(
            id=item_id(d["chunk_id"]),
            split=cand["split"],
            question=d.get("question", "").strip(),
            answer=d.get("answer", "").strip(),
            company=cand["company"],
            fiscal_year=d.get("fiscal_year") or cand["fiscal_year"],
            quarter=d.get("quarter", ""),
            period_style=d.get("period_style", "none"),
            doc_type=cand["doc_type"],
            gold_chunk_id=cand["chunk_id"],
            gold_doc_id=cand["doc_id"],
            gold_page_label=cand["page_label"],
            notes=d.get("notes", ""),
        )
        n_rel = len(relevant_ids(item, by_company[item.company])) if d.get("keep") else 0
        item.relevant_count = n_rel
        reason = manual.get(item.id) or check(d, cand, n_rel)
        review.append((item, cand, reason))
        if not reason:
            kept.append(item)

    with (EVAL / "qa_gold.jsonl").open("w") as f:
        for item in kept:
            f.write(json.dumps(item.__dict__, ensure_ascii=False) + "\n")

    lines = [
        "# Gold set review",
        "",
        f"{len(kept)} kept of {len(review)} drafted. For each item: is the question clear, "
        "is it answerable from the excerpt alone, and is the answer right? To drop one, "
        "add its id to `eval/rejections.txt` and rerun `eval/build_gold.py`.",
        "",
    ]
    for item, cand, reason in sorted(review, key=lambda r: (bool(r[2]), r[0].split, r[0].id)):
        status = f"REJECTED: {reason}" if reason else f"kept ({item.split})"
        excerpt = cand["text"].replace("\n", " ")
        a = item.answer
        excerpt = re.sub(re.escape(a), f"**{a}**", excerpt, count=1) if a else excerpt
        lines += [
            f"## {item.id}",
            f"- **Status:** {status}",
            f"- **Source:** {cand['company']} | {cand['title']} | {cand['period']} | "
            f"{cand['doc_type']} | p. {cand['page_label']}",
            f"- **Q:** {item.question or '-'}",
            f"- **A:** `{item.answer or '-'}`  ({item.period_style}; {item.quarter} "
            f"{item.fiscal_year}; {item.relevant_count} matching chunks)",
        ]
        if item.notes:
            lines.append(f"- **Notes:** {item.notes}")
        lines += ["", f"> {excerpt}", ""]
    (EVAL / "review.md").write_text("\n".join(lines))

    print(f"kept {len(kept)} of {len(review)} drafts ({len(missing)} candidates not drafted)")
    reasons = Counter(re.sub(r"[:'].*", "", r) for _, _, r in review if r)
    for reason, n in reasons.most_common():
        print(f"  rejected {n:3d}: {reason}")
    for key in ("split", "company", "doc_type", "period_style"):
        print(f"  {key}: {dict(Counter(getattr(i, key) for i in kept).most_common())}")


if __name__ == "__main__":
    main()
