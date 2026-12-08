"""Score generated answers on the gold set plus out-of-scope questions.

Usage:
  uv run python eval/run_answer_eval.py [--split test] [--mode hybrid+rerank] [--limit N]
                                        [--no-judge] [--fresh] [--set multihop]

--set multihop runs eval/multihop.jsonl instead: comparison and calculation questions
whose reference answers were looked up and computed by hand. Their references allow
rounding, so only the judge's verdict is meaningful there (the code match is not reported).

Every question is answered with the configured LLM (LLM_PROVIDER in .env), then graded by
ragqa.answer_eval: a code check that the gold figure appears in the answer, plus an LLM
judge for correctness and faithfulness. Out-of-scope questions (eval/out_of_scope.jsonl)
should all be answered "not found".

Results are appended to eval/results/answers_<llm>_<mode>.jsonl as they are produced, so
an interrupted run resumes where it stopped (--fresh starts over). The report goes to
eval/results/answer_report.md. With an API provider, token usage is printed at the end.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ragqa.answer_eval import AnswerResult, grade, summarize  # noqa: E402
from ragqa.config import get_settings  # noqa: E402
from ragqa.embeddings import get_embedder  # noqa: E402
from ragqa.evaluate import load_gold  # noqa: E402
from ragqa.generate import QAPipeline  # noqa: E402
from ragqa.index import VectorIndex  # noqa: E402
from ragqa.llm import OpenAILLM, get_llm  # noqa: E402
from ragqa.retrieve import MODES, Retrievers  # noqa: E402

RESULTS = ROOT / "eval" / "results"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="gold", choices=["gold", "multihop"], dest="qset")
    ap.add_argument("--split", default="test", choices=["test", "dev", "all"])
    ap.add_argument("--mode", default="hybrid+rerank", choices=MODES)
    ap.add_argument("--no-filters", action="store_true")
    ap.add_argument("-k", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="Only the first N gold questions")
    ap.add_argument("--no-judge", action="store_true", help="Skip the LLM judge")
    ap.add_argument("--no-out-of-scope", action="store_true")
    ap.add_argument("--fresh", action="store_true", help="Ignore saved answers")
    ap.add_argument("--no-decompose", action="store_true", help="Never split questions")
    ap.add_argument(
        "--per-query-k", type=int, default=3, help="Passages kept per sub-query when splitting"
    )
    ap.add_argument(
        "--judge-model",
        default="",
        help="OpenAI model for the judge (default: the answering LLM, which grades itself)",
    )
    args = ap.parse_args()

    s = get_settings()
    index_dir = s.index_dir if s.index_dir.is_absolute() else ROOT / s.index_dir
    embedder = get_embedder(s)
    index = VectorIndex.load(index_dir, embedder)
    retriever = Retrievers(index, embedder, index_dir).get(args.mode, not args.no_filters)
    llm = get_llm(s)
    if args.no_judge:
        judge = None
    elif args.judge_model:
        judge = OpenAILLM(args.judge_model, s.request_timeout)
    else:
        judge = llm
    planner = None if args.no_decompose else llm
    pipeline = QAPipeline(retriever, llm, k=args.k, planner=planner, per_query_k=args.per_query_k)

    multihop = args.qset == "multihop"
    if multihop:
        rows = [json.loads(line) for line in (ROOT / "eval/multihop.jsonl").open()]
        items = [(r["id"], r["question"], r["answer"]) for r in rows]
    else:
        gold_items = load_gold(ROOT / "eval/qa_gold.jsonl", args.split)
        items = [(i.id, i.question, i.answer) for i in gold_items]
    if args.limit:
        items = items[: args.limit]
    if not args.no_out_of_scope and not multihop:
        oos = [json.loads(line) for line in (ROOT / "eval/out_of_scope.jsonl").open()]
        items += [(o["id"], o["question"], "") for o in oos]

    config = (
        f"{args.mode}{'' if args.no_filters else '+filters'}"
        f"{'' if args.no_decompose else '+decompose'}"
        f"{'' if args.per_query_k == 3 else f'-pq{args.per_query_k}'}"
    )
    prefix = "multihop_" if multihop else "answers_"
    out = RESULTS / f"{prefix}{slug(llm.name)}_{slug(config)}.jsonl"
    RESULTS.mkdir(parents=True, exist_ok=True)
    done: dict[str, AnswerResult] = {}
    if out.exists() and not args.fresh:
        for line in out.open():
            r = AnswerResult(**json.loads(line))
            done[r.id] = r
    elif out.exists():
        out.unlink()

    todo = [it for it in items if it[0] not in done]
    print(f"{llm.name} | {config} | {len(items)} questions, {len(done)} already answered")
    start = time.time()
    with out.open("a") as f:
        for n, (item_id, question, gold) in enumerate(todo, 1):
            answer = pipeline.ask(question)
            result = grade(item_id, question, gold, answer, judge)
            done[item_id] = result
            f.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")
            f.flush()
            mark = {"correct": "+", "partial": "~", "not_found": "?"}.get(result.correctness, "x")
            print(f"  [{n}/{len(todo)}] {mark} {result.correctness:9s} {question[:80]}")

    results = [done[i] for i, _, _ in items if i in done]
    m = summarize(results)
    pct = {k: f"{v:.1%}" for k, v in m.items() if not k.startswith("n_")}
    if multihop:
        table = [
            f"## Comparison and calculation questions ({m['n_gold']})",
            "",
            "| Correct | Partial | Wrong | Said not found | Faithful | Uncited |",
            "|---:|---:|---:|---:|---:|---:|",
            f"| {pct['correct']} | {pct['partial']} | {pct['wrong']} | {pct['not_found']} | "
            f"{pct['faithful']} | {pct['uncited']} |",
        ]
    else:
        table = [
            f"## Gold questions ({m['n_gold']})",
            "",
            "| Correct | Partial | Wrong | Said not found | Answer match (code) | Faithful "
            "| Uncited |",
            "|---:|---:|---:|---:|---:|---:|---:|",
            f"| {pct['correct']} | {pct['partial']} | {pct['wrong']} | {pct['not_found']} | "
            f"{pct['answer_match']} | {pct['faithful']} | {pct['uncited']} |",
            "",
            f"## Out-of-scope questions ({m['n_out_of_scope']})",
            "",
            f"Correctly said not found: **{pct['abstained_out_of_scope']}**",
        ]
    lines = [
        "# Answer evaluation",
        "",
        f"LLM `{llm.name}`, retrieval `{config}`, k={args.k}, "
        f"{'set `multihop`' if multihop else f'split `{args.split}`'}. "
        f"Judge: {'none' if judge is None else judge.name}. "
        f"Generated {datetime.now():%Y-%m-%d %H:%M}.",
        "",
        *table,
        "",
        "## Answers that were not correct",
        "",
    ]
    for r in results:
        if r.kind == "gold" and r.correctness != "correct":
            lines.append(f"- **{r.correctness}** `{r.id}`: {r.question}  ")
            lines.append(f"  gold `{r.gold}` | answer: {r.answer[:400].replace(chr(10), ' ')}  ")
            if r.reason:
                lines.append(f"  judge: {r.reason}")
    if not multihop:
        lines += ["", "## Out-of-scope questions answered anyway", ""]
        lines += [
            f"- `{r.id}` {r.question}: {r.answer[:200].replace(chr(10), ' ')}"
            for r in results
            if r.kind == "out_of_scope" and not r.not_found
        ]
    else:
        lines += [
            "",
            "## All answers",
            "",
            *(
                f"- **{r.correctness}** `{r.id}`: {r.question}  \n"
                f"  answer: {r.answer[:400].replace(chr(10), ' ')}"
                for r in results
            ),
        ]
    report = RESULTS / (
        f"answer_report_multihop_{slug(llm.name)}_{slug(config)}.md"
        if multihop
        else "answer_report.md"
    )
    report.write_text("\n".join(lines) + "\n")

    print(
        f"\nCorrect {pct['correct']}, partial {pct['partial']}, faithful {pct['faithful']}, "
        f"out-of-scope abstained {pct['abstained_out_of_scope']} "
        f"({time.time() - start:.0f} s for {len(todo)} new)"
    )
    models = [("answers", llm)] + ([("judge", judge)] if judge not in (None, llm) else [])
    for role, model in models:
        usage = getattr(model, "usage", None)
        if usage:
            print(
                f"Tokens ({role}, {model.name}): {usage['input_tokens']:,} in, "
                f"{usage['output_tokens']:,} out, {usage['calls']} calls"
            )
    print(f"Report: {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
