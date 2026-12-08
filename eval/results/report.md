# Retrieval evaluation

77 questions, split `test`, 104,385 chunks, embedder `local:BAAI/bge-small-en-v1.5`. Generated 2026-12-08 12:38.

| Config | recall@5 | mrr@10 | ndcg@5 | doc@5 | p50_ms |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.675 | 0.569 | 0.436 | 0.688 | 2 |
| bm25 +filters | 0.831 | 0.715 | 0.533 | 0.896 | 29 |
| dense | 0.506 | 0.383 | 0.251 | 0.532 | 36 |
| dense +filters | 0.688 | 0.509 | 0.363 | 0.792 | 57 |
| hybrid | 0.649 | 0.505 | 0.345 | 0.636 | 22 |
| hybrid +filters | 0.805 | 0.648 | 0.469 | 0.857 | 46 |
| dense+rerank | 0.584 | 0.461 | 0.324 | 0.597 | 696 |
| dense+rerank +filters | 0.805 | 0.657 | 0.475 | 0.870 | 757 |
| hybrid+rerank | 0.740 | 0.597 | 0.440 | 0.701 | 668 |
| hybrid+rerank +filters | 0.883 | 0.727 | 0.558 | 0.909 | 809 |

## Breakdown for `hybrid+rerank +filters` (best MRR@10)

### By period style

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| date | 27 | 0.852 | 0.653 | 0.476 |
| label | 43 | 0.907 | 0.779 | 0.623 |
| none | 7 | 0.857 | 0.690 | 0.482 |

### By doc type

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| agm | 7 | 1.000 | 0.798 | 0.623 |
| annual_report | 13 | 0.846 | 0.676 | 0.514 |
| datasheet | 1 | 1.000 | 1.000 | 1.000 |
| earnings_call | 13 | 1.000 | 0.801 | 0.708 |
| financial_statements | 12 | 0.750 | 0.638 | 0.497 |
| form_20f | 3 | 0.667 | 0.556 | 0.276 |
| investor_presentation | 10 | 0.900 | 0.800 | 0.596 |
| press_release | 15 | 0.867 | 0.711 | 0.442 |
| regulatory_filing | 1 | 1.000 | 0.200 | 0.387 |
| sustainability_report | 2 | 1.000 | 1.000 | 1.000 |

### By company

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| HCLTech | 35 | 1.000 | 0.754 | 0.571 |
| Wipro | 42 | 0.786 | 0.704 | 0.548 |

### Misses for `hybrid+rerank +filters` (5)

- `wipro-fy02-q2-11774-indian-gaap-cons-sept-01-p4-c0`: What is the amortization period Wipro uses for technical know-how in its Indian GAAP accounting policies for the quarter ended September 2001? (answer `six years`)
- `wipro-fy19-q1-ifrs-financials-june-2018-p15-c1`: What was the total net carrying value of Wipro's intangible assets as at June 30, 2018? (answer `17,868`)
- `wipro-fy16-q2-11328-ifrs-press-release-q2-fy16-p1-c2`: What revenue range did Wipro guide for its IT Services business for the quarter ending December 31, 2015? (answer `1,841 million to $ 1,878 million`)
- `wipro-fy26-integrated-annual-report-2025-26-p140-c0`: On what date was Azim Premji first appointed to Wipro's board? (answer `1-Sep-1968`)
- `wipro-fy12-q3-11476-ifrs-press-release-q3-fy-12-p6-c3`: What were Wipro's total liabilities in rupees millions as of December 31, 2011? (answer `156,555`)
