"""Score every retrieval configuration on the gold set.

Usage: uv run python eval/run_eval.py [--split test|dev|all] [--modes bm25,dense,...]

Runs each of the five retrieval modes with and without query-aware filters over
eval/qa_gold.jsonl and writes:

* eval/results/per_query.csv - one row per (question, configuration)
* eval/results/report.md     - the metrics table, plus breakdowns for the best setup

Recall@5 is the share of questions with a relevant chunk in the top 5, MRR@10 the mean
reciprocal rank of the first relevant chunk, nDCG@5 rewards ranking several relevant
chunks high, and doc@5 checks whether the source document itself was retrieved.
Relevance is defined in ragqa.evaluate.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ragqa.config import get_settings  # noqa: E402
from ragqa.embeddings import get_embedder  # noqa: E402
from ragqa.evaluate import load_gold, relevant_ids, run, summarize  # noqa: E402
from ragqa.index import VectorIndex  # noqa: E402
from ragqa.retrieve import MODES, FilteredRetriever, Retriever, Retrievers  # noqa: E402

RESULTS = ROOT / "eval" / "results"


class FigureLookup(Retriever):
    """Scores FilteredRetriever.retrieve_figure through the ordinary retrieve() call."""

    def __init__(self, filtered: FilteredRetriever) -> None:
        self.filtered = filtered

    def retrieve(self, query, k=5, allowed=None):
        return self.filtered.retrieve_figure(query, k)


def table(rows: list[tuple[str, dict]], cols: list[str]) -> list[str]:
    out = ["| Config | " + " | ".join(cols) + " |", "|---|" + "---:|" * len(cols)]
    for name, m in rows:
        cells = [f"{m[c]:.0f}" if c in ("n", "p50_ms") else f"{m[c]:.3f}" for c in cols]
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["test", "dev", "all"])
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--gold", type=Path, default=ROOT / "eval" / "qa_gold.jsonl")
    ap.add_argument("--name", default="", help="Suffix for the output files (report_<name>.md)")
    ap.add_argument("--filters-only", action="store_true", help="Skip the unfiltered runs")
    ap.add_argument(
        "--figure",
        action="store_true",
        help="Also score filtered modes with retrieve_figure (the lookup used for sub-queries)",
    )
    args = ap.parse_args()

    s = get_settings()
    index_dir = ROOT / s.index_dir if not s.index_dir.is_absolute() else s.index_dir
    embedder = get_embedder(s)
    index = VectorIndex.load(index_dir, embedder)
    retrievers = Retrievers(index, embedder, index_dir, log=print)
    items = load_gold(args.gold, args.split)
    if not items:
        sys.exit(f"No gold items for split {args.split!r} in {args.gold}")
    print(f"{len(items)} questions ({args.split}), {len(index.chunks):,} chunks")

    relevant = {i.id: relevant_ids(i, index.chunks) for i in items}
    by_id = {i.id: i for i in items}
    all_results = []
    summary: list[tuple[str, dict]] = []
    for mode in args.modes.split(","):
        for use_filters in (True,) if args.filters_only else (False, True):
            name = f"{mode}{' +filters' if use_filters else ''}"
            retriever = retrievers.get(mode, use_filters)  # type: ignore[arg-type]
            retriever.retrieve(items[0].question, 10)  # warm-up: load models outside timing
            results = run(retriever, items, index.chunks, name, relevant=relevant)
            all_results += results
            summary.append((name, summarize(results)))
            m = summary[-1][1]
            print(
                f"  {name:24s} R@5 {m['recall@5']:.3f}  MRR {m['mrr@10']:.3f}  {m['p50_ms']:.0f} ms"
            )
            if args.figure and use_filters:
                name = f"{mode} +filters +figure"
                figure = FigureLookup(retriever)  # type: ignore[arg-type]
                results = run(figure, items, index.chunks, name, relevant=relevant)
                all_results += results
                summary.append((name, summarize(results)))
                m = summary[-1][1]
                print(
                    f"  {name:24s} R@5 {m['recall@5']:.3f}  MRR {m['mrr@10']:.3f}  "
                    f"{m['p50_ms']:.0f} ms"
                )

    RESULTS.mkdir(parents=True, exist_ok=True)
    suffix = f"_{args.name}" if args.name else ""
    with (RESULTS / f"per_query{suffix}.csv").open("w", newline="") as f:
        fields = [
            "id",
            "config",
            "rank",
            "hit5",
            "rr10",
            "ndcg5",
            "doc_hit5",
            "ms",
            "company",
            "doc_type",
            "period_style",
            "question",
            "answer",
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in all_results:
            i = by_id[r.id]
            w.writerow(
                {
                    **r.to_dict(),
                    "company": i.company,
                    "doc_type": i.doc_type,
                    "period_style": i.period_style,
                    "question": i.question,
                    "answer": i.answer,
                }
            )

    best = max(summary, key=lambda x: (x[1]["mrr@10"], x[1]["recall@5"]))[0]
    cols = ["recall@5", "mrr@10", "ndcg@5", "doc@5", "p50_ms"]
    lines = [
        "# Retrieval evaluation",
        "",
        f"{len(items)} questions, split `{args.split}`, {len(index.chunks):,} chunks, "
        f"embedder `{embedder.name}`. Generated {datetime.now():%Y-%m-%d %H:%M}.",
        "",
        *table(summary, cols),
        "",
        f"## Breakdown for `{best}` (best MRR@10)",
    ]
    best_results = [r for r in all_results if r.config == best]
    for key in ("period_style", "doc_type", "company"):
        groups = defaultdict(list)
        for r in best_results:
            groups[getattr(by_id[r.id], key)].append(r)
        rows = [(g, summarize(rs)) for g, rs in sorted(groups.items())]
        lines += ["", f"### By {key.replace('_', ' ')}", "", *table(rows, ["n", *cols[:3]])]
    misses = [r for r in best_results if not r.rank]
    lines += ["", f"### Misses for `{best}` ({len(misses)})", ""]
    lines += [f"- `{r.id}`: {by_id[r.id].question} (answer `{by_id[r.id].answer}`)" for r in misses]
    report = RESULTS / f"report{suffix}.md"
    report.write_text("\n".join(lines) + "\n")
    print(f"Report: {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
