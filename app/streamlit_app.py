"""Streamlit front end: ask a question, read a cited answer, inspect the sources.

Run from the repository root:  uv run streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import streamlit as st

from ragqa.companies import company_names
from ragqa.config import get_settings
from ragqa.embeddings import get_embedder
from ragqa.filters import parse_filters
from ragqa.generate import Answer, QAPipeline
from ragqa.index import Hit, VectorIndex
from ragqa.llm import LLMError, get_llm
from ragqa.retrieve import MODES, Retrievers

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "eval" / "results" / "report.md"

EXAMPLES = [
    "What was Wipro's IT services revenue in Q2 FY27?",
    "How much did HCLTech pay IBM according to the Q3 FY21 earnings call?",
    "What was HCLTech's revenue for the quarter ended March 31, 2015?",
    "What were Wipro's total GHG emissions in FY18?",
    "Which Singapore wealth consulting firm did HCLTech agree to acquire in January 2026?",
]

TITLE = f"{company_names().replace(' and ', ' & ')} filings Q&A"
st.set_page_config(page_title=TITLE, page_icon="📑", layout="wide")


# ---------------------------------------------------------------- cached resources


@st.cache_resource(show_spinner="Loading the index...")
def load_index(index_dir: Path):
    embedder = get_embedder(get_settings())
    index = VectorIndex.load(index_dir, embedder)
    return index, Retrievers(index, embedder, index_dir)


@st.cache_resource(show_spinner=False)
def load_llm():
    return get_llm(get_settings())


@st.cache_data(show_spinner=False, max_entries=64)
def render_page(doc_id: str, company: str, page: int) -> bytes | None:
    """PNG of one PDF page, or None if the PDF isn't available locally."""
    import pypdfium2 as pdfium

    path = RAW / company.lower() / f"{doc_id}.pdf"
    if not path.exists():
        return None
    pdf = pdfium.PdfDocument(path)
    try:
        image = pdf[page - 1].render(scale=1.4).to_pil()
    finally:
        pdf.close()
    from io import BytesIO

    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------- rendering helpers


def safe_markdown(text: str) -> str:
    """Escape HTML and markdown math (`$` would start LaTeX), keep line breaks."""
    return html.escape(text).replace("$", "\\$").replace("\n", "  \n")


def render_answer_text(answer: Answer) -> str:
    text = safe_markdown(answer.text)

    def badge(m: re.Match) -> str:
        nums = re.split(r"\s*[,;]\s*", m.group(1))
        out = []
        for n in nums:
            ok = int(n) in answer.cited
            color = "#1f6feb" if ok else "#cf222e"
            out.append(f"<sup style='color:{color};font-weight:600'>[{n}]</sup>")
        return "".join(out)

    return re.sub(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]", badge, text)


def show_hit(n: int, hit: Hit, cited: bool, key: str) -> None:
    c = hit.chunk
    marker = "✅ cited" if cited else "not cited"
    with st.expander(f"[{n}] {c.citation()} · {marker}", expanded=False):
        meta = f"{c.doc_type.replace('_', ' ')} · chunk `{c.chunk_id}` · score {hit.score:.3f}"
        st.caption(meta)
        st.markdown(safe_markdown(c.text))
        if st.toggle("Show the PDF page", key=f"{key}-page-{n}"):
            png = render_page(c.doc_id, c.company, c.page)
            if png:
                st.image(png, caption=f"{c.title}, PDF page {c.page}")
            else:
                st.info("The source PDF is not in data/raw/ on this machine.")


def show_answer(answer: Answer, key: str) -> None:
    if answer.sub_queries:
        st.caption("Searched for: " + " · ".join(answer.sub_queries))
    if answer.not_found:
        st.warning(answer.text)
    else:
        st.markdown(render_answer_text(answer), unsafe_allow_html=True)
    if answer.unsupported:
        st.error("The answer cites no source, so it cannot be checked. Treat it as unverified.")
    if answer.invalid_citations:
        st.caption(f"Ignored citations to sources that don't exist: {answer.invalid_citations}")
    st.caption(
        f"{answer.model} · filters: {answer.filters} · retrieval {answer.retrieval_ms:.0f} ms"
        + (f" · generation {answer.generation_ms / 1000:.1f} s" if answer.generation_ms else "")
    )
    cited = [(n, h) for n, h in enumerate(answer.hits, 1) if n in answer.cited]
    rest = [(n, h) for n, h in enumerate(answer.hits, 1) if n not in answer.cited]
    if cited:
        st.markdown("**Sources cited**")
        for n, h in cited:
            show_hit(n, h, True, key)
    if rest:
        st.markdown("**Other retrieved passages**" if cited else "**Retrieved passages**")
        for n, h in rest:
            show_hit(n, h, False, key)


# ---------------------------------------------------------------- sidebar

settings = get_settings()
try:
    index, retrievers = load_index(
        settings.index_dir if settings.index_dir.is_absolute() else ROOT / settings.index_dir
    )
except FileNotFoundError:
    st.error("No index found. Build one first: `uv run ragqa ingest data/raw`.")
    st.stop()

with st.sidebar:
    st.header("Settings")
    mode = st.selectbox(
        "Retrieval mode",
        MODES,
        index=MODES.index("hybrid+rerank"),
        help="hybrid = BM25 + embeddings merged with reciprocal-rank fusion; "
        "rerank = cross-encoder re-scoring of the top candidates.",
    )
    use_filters = st.toggle(
        "Filter by company and period in the question",
        value=True,
        help="'Q2 FY27', 'quarter ended March 31, 2015' or 'HCLTech' restrict the search "
        "to matching documents.",
    )
    k = st.slider("Passages sent to the LLM", 3, 10, 6)
    decompose = st.toggle(
        "Split comparisons into sub-searches",
        value=True,
        help="For comparisons, ratios and changes over time, the LLM first writes one "
        "search per fact needed (e.g. each company's profit and headcount).",
    )
    generate = st.toggle(
        "Generate an answer",
        value=True,
        help="Off: show retrieved passages only (instant, no LLM call).",
        key="generate",
    )
    st.divider()
    llm_label = {
        "ollama": f"Ollama · {settings.ollama_model}",
        "openai": f"OpenAI · {settings.openai_model}",
        "anthropic": f"Anthropic · {settings.anthropic_model}",
        "mock": "Mock (offline test model)",
    }[settings.llm_provider]
    st.caption(f"**LLM:** {llm_label}  \n**Embeddings:** {index.meta.get('embedder', '')}")
    st.caption(
        f"**Corpus:** {index.meta.get('num_docs', 0):,} documents, {len(index.chunks):,} "
        f"passages from {company_names()} investor-relations filings."
    )
    if settings.llm_provider == "ollama":
        st.caption("Local models can take a minute or more per answer on a laptop.")


# ---------------------------------------------------------------- main

st.title(TITLE)
st.caption(
    "Answers come only from the companies' annual reports, results, earnings calls and "
    "filings. Every claim cites the passage it came from; open a source to check it."
)

ask_tab, compare_tab, eval_tab = st.tabs(["Ask", "Compare retrieval modes", "Evaluation"])

with ask_tab:
    cols = st.columns(len(EXAMPLES))
    for col, example in zip(cols, EXAMPLES, strict=True):
        if col.button(example, width="stretch"):
            st.session_state["question"] = example
    with st.form("ask"):
        question = st.text_input(
            "Question", key="question", placeholder="e.g. What was Wipro's attrition in Q4 FY24?"
        )
        submitted = st.form_submit_button("Ask", type="primary")

    if submitted and question.strip():
        retriever = retrievers.get(mode, use_filters)
        if generate:
            with st.spinner("Retrieving passages and writing the answer..."):
                try:
                    llm = load_llm()
                    planner = llm if decompose else None
                    answer = QAPipeline(retriever, llm, k=k, planner=planner).ask(question.strip())
                except LLMError as e:
                    st.error(f"The LLM failed: {e}")
                    st.stop()
        else:
            import time

            start = time.perf_counter()
            hits = retriever.retrieve(question.strip(), k)
            filters = getattr(retriever, "last_filters", None)
            answer = Answer(
                question.strip(),
                "",
                hits,
                filters=filters.describe() if filters else "off",
                model="retrieval only",
                retrieval_ms=(time.perf_counter() - start) * 1000,
            )
        st.session_state.setdefault("history", []).insert(0, (answer, generate))

    for i, (answer, generated) in enumerate(st.session_state.get("history", [])):
        st.subheader(answer.question)
        if generated:
            show_answer(answer, key=f"h{i}")
        else:
            st.caption(f"filters: {answer.filters} · retrieval {answer.retrieval_ms:.0f} ms")
            for n, h in enumerate(answer.hits, 1):
                show_hit(n, h, False, key=f"h{i}")
        st.divider()

with compare_tab:
    st.markdown(
        "Run the same question through every retrieval mode and see where each one ranks "
        "the passages. No LLM is involved."
    )
    with st.form("compare"):
        cq = st.text_input("Question", value=EXAMPLES[0], key="compare_q")
        cfilters = st.toggle("Filter by company and period", value=True, key="compare_f")
        ck = st.slider("Passages per mode", 3, 10, 5, key="compare_k")
        go = st.form_submit_button("Compare", type="primary")
    if go and cq.strip():
        if cfilters:
            st.caption(f"Filters from the question: {parse_filters(cq).describe()}")
        results = {}
        with st.spinner("Searching with every mode..."):
            for m in MODES:
                results[m] = retrievers.get(m, cfilters).retrieve(cq.strip(), ck)
        seen: dict[str, int] = {}
        for hits in results.values():
            for h in hits:
                seen[h.chunk.chunk_id] = seen.get(h.chunk.chunk_id, 0) + 1
        for col, (m, hits) in zip(st.columns(len(MODES)), results.items(), strict=True):
            col.markdown(f"**{m}**")
            for r, h in enumerate(hits, 1):
                shared = seen[h.chunk.chunk_id]
                col.markdown(
                    f"{r}. {html.escape(h.chunk.citation())}  \n"
                    f"<span style='color:gray;font-size:0.8em'>found by {shared}/"
                    f"{len(MODES)} modes</span>",
                    unsafe_allow_html=True,
                )
                col.caption(safe_markdown(h.chunk.text[:220]) + "...")

with eval_tab:
    if REPORT.exists():
        st.markdown(REPORT.read_text().replace("# Retrieval evaluation", "", 1))
    else:
        st.info("No evaluation report yet. Run `uv run python eval/run_eval.py`.")
    gold = ROOT / "eval" / "qa_gold.jsonl"
    if gold.exists():
        with st.expander("Gold questions"):
            rows = [json.loads(line) for line in gold.open()]
            st.dataframe(
                [
                    {k: r[k] for k in ("split", "company", "doc_type", "question", "answer")}
                    for r in rows
                ],
                width="stretch",
            )
