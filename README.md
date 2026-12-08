# RAG-Based Document Q&A System

Ask questions about 27 years of Indian IT-services financial filings and get answers that cite their source. The corpus is 1.4 GB: 1,170 PDFs, about 104,000 chunks. Retrieval combines BM25 keyword search, FAISS dense vectors, cross-encoder re-ranking, and filters that read the company and fiscal period from the question. An evaluation compares these against a BM25 keyword-search baseline.

> Status: **milestone 3 of 6**. Done so far: ingestion at scale and five retrieval modes, each with optional metadata filters. Cited answers, the UI and the full evaluation come next (see [PLAN.md](PLAN.md)).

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

## Quickstart

```bash
uv sync --extra local                                     # Python 3.12 venv + deps (extra adds torch/sentence-transformers)
cp .env.example .env                                      # pick providers / add keys
uv run --group scripts python scripts/build_manifest.py   # optional: re-crawl the IR pages
uv run python scripts/download_data.py                    # 1.4 GB into data/raw/<company>/
uv run ragqa ingest data/raw                              # ~50 min on an M-series Mac; resumable
uv run ragqa search "Wipro large deal bookings in the September 2026 quarter" --mode hybrid+rerank --filters
uv run pytest                                             # offline, mock mode, no keys needed
```

## How ingestion works

- **Text extraction:** pypdf extracts the text page by page. Encrypted PDFs that open with an empty password are supported through `cryptography`.
- **Cleaning:**
  - Header and footer lines that repeat across pages are removed.
  - The rupee symbol, which pypdf reads as "I", is restored to "₹".
  - Words hyphenated across line breaks are re-joined.
- **Printed page numbers:** many reports store no page-label metadata, so the printed page numbers are inferred from the text. In the FY26 Wipro report, PDF page 41 is printed as "67". Pages whose number can't be determined are cited as "N (pdf)" rather than given a guessed number.
- **Chunking:** each page is split into chunks of up to 1,200 characters with 200 characters of overlap. Chunks never cross a page boundary, so each chunk cites exactly one page.
- **Context header:** before embedding and keyword indexing, each chunk gets a header line such as `Wipro | Q2 FY27 | press release | Press Release`. With 27 years of near-identical quarterly filings, a chunk saying "revenue grew 2.1%" is useless unless it also says whose revenue and which quarter.
- **Parallel and resumable:** PDFs are parsed in worker processes while the main process embeds chunks on the GPU (MPS). Each finished document is cached, so an interrupted build resumes where it stopped and adding new filings embeds only the new documents. The cache key includes the embedding model and chunk settings, so changing either never reuses stale vectors.

## Retrieval

| Mode | How it works |
|---|---|
| `bm25` | Keyword search with `bm25s`. Numbers are kept as tokens ("2,611" matches "2611"). This is the baseline. |
| `dense` | Exact cosine search in FAISS over `bge-small-en-v1.5` embeddings |
| `hybrid` | BM25 and dense results merged with reciprocal-rank fusion (k=60) |
| `dense+rerank`, `hybrid+rerank` | The top 30 results re-scored by the `ms-marco-MiniLM-L-6-v2` cross-encoder |

**Metadata filters (`--filters`).** The question is parsed for a company and a fiscal period, using the Indian April-to-March fiscal calendar. For example, "September 2026 quarter" means Q2 FY27. The search is then restricted to matching chunks with an exact filtered search (a FAISS `IDSelector` and a bm25s `weight_mask`). If the question names no period, or no chunk matches, the search falls back to the whole corpus.

Early spot checks on four development questions gave these ranks of the first correct chunk (lower is better, "-" means not in the top 5):

| Mode | no filters | with filters |
|---|---|---|
| bm25 | -, 1, 1, 4 | 4, 1, 1, 1 |
| dense | 1, -, -, - | 1, 2, 3, - |
| hybrid+rerank | 1, 4, 1, 1 | **1, 1, 1, 1** |

These four questions were used during development, so they show the method works but are not evidence of how well it works. The held-out evaluation set (milestone 5) is the real measurement.

## Providers

Set these in `.env`:

| Setting | Options |
|---|---|
| `LLM_PROVIDER` | `openai`, `anthropic`, `ollama` (local, free), `mock` (offline, deterministic) |
| `EMBED_PROVIDER` | `openai`, `local` (BAAI/bge-small-en-v1.5), `ollama`, `mock` |

- **Anthropic credentials:** run `ant auth login`, or set `ANTHROPIC_API_KEY`.
- **OpenAI credentials:** set `OPENAI_API_KEY`.
- **Local models:** run `ollama serve` and `ollama pull qwen2.5:7b`.
