# RAG-Based Document Q&A System

Ask questions about 27 years of Indian IT-services financial filings and get answers that cite the page they came from. The corpus is 1,170 investor-relations PDFs (1.4 GB, about 104,000 chunks) from Wipro and HCLTech.

Retrieval combines BM25 keyword search, FAISS dense vectors, cross-encoder re-ranking, and filters that read the company and fiscal period from the question. The answer step cites every claim, says "not found" when the documents don't answer, and does arithmetic in code rather than in the model. Everything is measured on held-out questions against a BM25 keyword-search baseline.

## Results

**Retrieval** (77 held-out questions, 104,385 chunks; [full report](eval/results/report.md)):

| Configuration | Recall@5 | MRR@10 | nDCG@5 | Latency (p50) |
|---|---:|---:|---:|---:|
| BM25 keyword search (baseline) | 0.688 | 0.580 | 0.440 | 2 ms |
| Dense (FAISS, bge-small) | 0.506 | 0.386 | 0.254 | 38 ms |
| Hybrid + cross-encoder re-rank | 0.740 | 0.604 | 0.444 | 680 ms |
| BM25 + query-aware filters | 0.844 | 0.726 | 0.548 | 31 ms |
| **Hybrid + re-rank + filters** | **0.883** | **0.727** | **0.560** | 783 ms |

Re-ranked hybrid search with filters finds a relevant passage in the top 5 for 88% of questions, against 69% for keyword search: **+19.5 points of recall@5 and +0.15 MRR**. Most of that gain comes from the filters. In 27 years of near-identical quarterly filings, "revenue grew 2.1%" is useless without knowing whose revenue and which quarter. Dense retrieval alone is the weakest mode, because a small embedding model struggles to tell one quarter's figures from the next. BM25 with filters comes close to the best setup (recall@5 0.844, same MRR) at 25 times lower latency. The re-ranker earns its cost mainly in recall.

**Answers** (gpt-4o-mini answering, gpt-4o grading; [report](eval/results/answer_report.md)):

| Question set | n | Correct | Faithful to cited passages | Uncited | Notes |
|---|---:|---:|---:|---:|---|
| Single-fact questions | 77 | **88.3%** | 96.1% | 0% | Most errors read the wrong row, column or unit of a table |
| Out-of-scope questions | 20 | **100% refused** | | | Other companies, future years, events that never happened |
| Comparison and calculation | 11 | **45%** (gpt-4o: 55%) | 45% (gpt-4o: 64%) | | See [Limitations](#limitations) |

An answer counts as faithful only if every figure in it appears in a cited passage as the same item, for the same period, in the same unit. A digit match from the wrong row of a table counts as unfaithful.

### What the evaluation changed

The evaluation was used to find failures, not just to report a score. Each change below was kept only if it held up:

| Change | Result |
|---|---|
| Query-aware company and fiscal-period filters | recall@5 0.740 → 0.883 (kept) |
| Glossary that rewrites everyday words into filing terms ("cash reserve" → "gross cash") | Broad version cost one gold question; narrowed to terms the filings never use (kept, narrowed) |
| Arithmetic moved out of the model: it writes `{{calc: ...}}` and code evaluates it | Fixed a 10x error in profit per employee (kept) |
| Telling the model when no passage matches the period asked about | Out-of-scope refusals 95% → 100% (kept) |
| Stricter judge (gpt-4o instead of the answering model grading itself) | Faithfulness 100% → 93.5%: the self-grading judge missed real errors (kept) |
| Removing dates from the search text once the period filter applies | recall@5 0.883 → 0.844 (dropped) |
| More passages per sub-question in comparisons (3 → 5) | Comparison questions 4/11 → 3/11 correct (dropped) |
| A larger re-rank pool (30 → 100 candidates) | Headline lookups 0.545 → 0.591 recall@5, main set 0.883 → 0.857, 3x latency (dropped) |
| Adding "year ended March 31, 2026" to questions that say "FY26" | Main set recall@5 0.883 → 0.766 (dropped) |
| Reserving result slots for press releases, datasheets and presentations, in every search | Headline lookups 0.545 → 0.727, but main set 0.883 → 0.831 (dropped as a default) |
| The same, only for the planner's single-figure lookups, with full-year figures taken from Q4 summaries and summary pages widened to the whole page | Headline lookups 0.545 → **0.773** recall@5; comparison answers with gpt-4o 3/11 → 6/11 (kept) |
| Re-checking the conclusion once the calculations are filled in | The model had been choosing "higher" or "lower" before seeing the computed numbers (kept; it may change only wording, and code rejects a rewrite that changes any number or citation) |

## Limitations

- **Comparison questions are still weak.** On the 11 hand-verified comparison and calculation questions ([eval/multihop.jsonl](eval/multihop.jsonl)), gpt-4o-mini gets 5 right and gpt-4o gets 6 plus 1 partial. The first diagnosis was retrieval: headline figures sit in short press-release highlight lists, which lost out to the 20-F and annual report of the same year, the two documents that filled 70-80% of the top 100 results. A 22-question headline-lookup set ([eval/headline_gold.jsonl](eval/headline_gold.jsonl), a diagnostic built from these failures, so not held out) measures that: the best single search finds the figure in the top 5 only 55% of the time. Routing the planner's lookups to summary documents raised this to 77%. Most remaining failures are now in reading: one company's figure attributed to the other, and a datasheet whose layout separates the headcount from its label. That points at table-aware extraction and a stronger answering model.
- **Tables lose their structure.** pypdf flattens tables into lines of numbers, so a figure can end up several lines away from its label. Most wrong single-fact answers come from reading the wrong row, column or unit. The fix is table-aware extraction, which means re-processing the whole corpus.
- **The gold questions were written by an LLM**, one per sampled chunk, then filtered by code checks: the answer must be copied verbatim from the chunk, the company must be named, and the answer must be distinctive. A human review of every item ([eval/review.md](eval/review.md)) is pending. The comparison set's answers were looked up and computed by hand.
- **Small samples.** With 77 questions, each one is worth 1.3 points, so differences of about 3 points between runs are noise. The comparison set is 11 questions.
- **Scanned PDFs are skipped.** 19 documents have no text layer, and OCR is out of scope.

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        A[IR pages] -->|build_manifest.py| B[manifest: company, doc type, FY, quarter]
        B -->|download_data.py| C[1,170 PDFs]
        C -->|pypdf, cleaning, page labels| D[chunks: 1,200 chars, one page each, context header]
        D --> E[(FAISS IndexFlatIP<br/>bge-small)]
        D --> F[(BM25 index)]
    end
    subgraph Question answering
        Q[question] --> P{compound?}
        P -->|yes| S[LLM planner: up to 4 sub-questions]
        P -->|no| R
        S --> R[filters: company + fiscal period<br/>glossary expansion]
        R --> E & F
        E & F --> RRF[reciprocal-rank fusion] --> X[cross-encoder re-rank]
        X --> G[LLM: numbered passages, cite n, or NOT_FOUND]
        G --> K[calc: evaluate arithmetic in code]
        K --> V[check citations] --> O[answer + cited pages]
    end
```

## Quickstart

```bash
uv sync --all-extras                                      # Python 3.12 venv; extras add torch, sentence-transformers, streamlit
cp .env.example .env                                      # pick providers, add keys
uv run --group scripts python scripts/build_manifest.py   # optional: re-crawl the IR pages
uv run python scripts/download_data.py                    # 1.4 GB into data/raw/<company>/
uv run ragqa ingest data/raw                              # ~50 min on an M-series Mac; resumable
uv run ragqa ask "Which company had more gross cash at the end of FY26, Wipro or HCLTech?" --sources
uv run streamlit run app/streamlit_app.py --server.address localhost
uv run pytest                                             # offline, mock mode, no keys needed
```

Re-running the evaluations:

```bash
uv run python eval/run_eval.py                                     # retrieval: every mode, with and without filters
uv run python eval/run_answer_eval.py --judge-model gpt-4o         # answers + out-of-scope (~$0.25 per run)
uv run python eval/run_answer_eval.py --set multihop --judge-model gpt-4o
uv run python eval/run_eval.py --gold eval/headline_gold.jsonl --split all --name headline \
    --modes bm25,hybrid+rerank --filters-only --figure          # headline-figure lookups
```

Answer runs are saved line by line, so an interrupted run resumes where it stopped.

## The app

`app/streamlit_app.py` has three tabs:

- **Ask:** shows the answer with numbered citation badges, the cited passages, and the other retrieved passages. The source PDF page can be rendered beside them. Compound questions show the sub-searches they were split into.
- **Compare retrieval modes:** the same question run through every mode side by side.
- **Evaluation:** the retrieval report and the gold questions.

The sidebar switches retrieval mode, filters, question splitting and answer generation. With generation off, the app does retrieval only and needs no API key.

## How it works

### Ingestion

- **Text extraction:** pypdf extracts the text page by page. Encrypted PDFs that open with an empty password are supported through `cryptography`.
- **Cleaning:**
  - Header and footer lines that repeat across pages are removed.
  - The rupee symbol, which pypdf reads as "I", is restored to "₹".
  - Words hyphenated across line breaks are re-joined.
- **Printed page numbers:** many reports store no page-label metadata, so the printed page numbers are inferred from the text. In the FY26 Wipro report, PDF page 41 is printed as "67". Pages whose number can't be determined are cited as "N (pdf)" rather than given a guessed number.
- **Chunking:** each page is split into chunks of up to 1,200 characters with 200 characters of overlap. Chunks never cross a page boundary, so each chunk cites exactly one page.
- **Context header:** before embedding and keyword indexing, each chunk gets a header line such as `Wipro | Q2 FY27 | press release | Press Release`. With 27 years of near-identical quarterly filings, a chunk saying "revenue grew 2.1%" is useless unless it also says whose revenue and which quarter.
- **Parallel and resumable:** PDFs are parsed in worker processes while the main process embeds chunks on the GPU (MPS). Each finished document is cached, so an interrupted build resumes where it stopped and adding new filings embeds only the new documents. The cache key includes the embedding model and chunk settings, so changing either never reuses stale vectors.

### Retrieval

| Mode | How it works |
|---|---|
| `bm25` | Keyword search with `bm25s`. Numbers are kept as tokens, so "2,611" matches "2611". This is the baseline. |
| `dense` | Exact cosine search in FAISS over `bge-small-en-v1.5` embeddings |
| `hybrid` | BM25 and dense results merged with reciprocal-rank fusion (k=60) |
| `dense+rerank`, `hybrid+rerank` | The top 30 results re-scored by the `ms-marco-MiniLM-L-6-v2` cross-encoder |

**Query-aware filters.** The question is parsed for companies and fiscal periods, using each company's own fiscal calendar from [companies.json](src/ragqa/companies.json). HCLTech's fiscal year ran July to June until 2016, so "September 2014 quarter" means Q1 FY15 for HCLTech and Q2 FY15 for Wipro. The search is then limited to matching chunks with an exact filtered search, using a FAISS `IDSelector` and a bm25s weight mask. A few further rules:

- A Q4 question also searches that year's annual report.
- A question that names no period but compares companies, or asks for the "latest", is limited to each company's two most recent fiscal years.
- If nothing matches, for example a year the corpus doesn't cover, the search runs unfiltered and the answer step is told the passages are from other periods.
- A question naming several companies is searched once per company, and the results are interleaved so one company can't take every slot.

### Answers

- **Numbered passages and citations.** The model gets numbered passages and must cite `[n]` for every claim. Citations to passages it wasn't given are flagged, and an answer with no valid citation is marked unsupported.
- **Not-found sentinel.** If the passages don't answer the question, the model must reply with a fixed "not found" sentence, which the code detects.
- **Arithmetic in code.** For ratios, differences and per-employee figures, the model writes `{{calc: 131974 / 242156}}`. Code evaluates it with an AST walk that allows only arithmetic, and the result goes into the answer.
- **Question splitting.** A compound question ("profit per employee", "compare", "from FY25 to FY26") goes to an LLM planner. It writes up to four self-contained sub-questions, one company and one figure each. Their passages are pooled for one answer.
- **Figure lookups.** Each sub-question alternates results between summary documents (press releases, datasheets, investor presentations) and the ordinary search. A full-year figure is looked for in that year's Q4 results. A summary-document hit is widened to the rest of its page, because highlight lists are often split across chunks.
- **Conclusion check.** When an answer contains calculations, the filled-in draft goes back to the model to correct comparison words ("higher", "increased") against the computed numbers. Code accepts the rewrite only if every number and citation is unchanged.

### Providers

Set these in `.env`:

| Setting | Options |
|---|---|
| `LLM_PROVIDER` | `openai`, `anthropic`, `ollama` (local, free), `mock` (offline, deterministic) |
| `EMBED_PROVIDER` | `openai`, `local` (BAAI/bge-small-en-v1.5), `ollama`, `mock` |

- **Anthropic credentials:** run `ant auth login`, or set `ANTHROPIC_API_KEY`.
- **OpenAI credentials:** set `OPENAI_API_KEY`.
- **Local models:** run `ollama serve` and `ollama pull qwen2.5:7b`. They work, but a 7B model on a 16 GB laptop takes minutes per answer and makes more unit and arithmetic errors.

The results above use local embeddings and OpenAI for answers and grading. 137 tests run offline in mock mode.

## Dataset

The dataset is public investor-relations filings from two NSE-listed IT services companies:

| Company | PDFs | Size | Years | Chunks |
|---|---|---|---|---|
| Wipro Limited (NSE: WIPRO, NYSE: WIT) | 827 | 0.86 GB | FY2000 to Q2 FY27 | 73,505 |
| HCLTech (NSE: HCLTECH) | 343 | 0.53 GB | FY2001 to Q2 FY27 | 30,880 |

It covers:
- annual reports and Form 20-F filings
- quarterly press releases
- earnings-call transcripts
- investor presentations and datasheets
- audited financial statements
- sustainability and ESG reports
- AGM transcripts

`scripts/build_manifest.py` crawls each company's investor-relations pages and labels every document with its company, type, fiscal year and quarter. These labels come from the page structure, because the file names are often uninformative (for example `FinancialResults_1.pdf`).

The PDFs are not stored in this repo. `scripts/download_data.py` downloads them and records SHA-256 checksums. It uses 4 parallel connections, retries failures and resumes interrupted runs.

Ingestion results:
- **1,149 documents indexed.**
- **19 documents had no text layer.** These are scanned images, and OCR is out of scope.
- **2 corrupted FY2000 PDFs could not be parsed.**
- **1 link failed to download.** It returned a web page instead of a PDF.
