# Retrieval evaluation

22 questions, split `all`, 104,385 chunks, embedder `local:BAAI/bge-small-en-v1.5`. Generated 2026-12-08 15:46.

| Config | recall@5 | mrr@10 | ndcg@5 | doc@5 | p50_ms |
|---|---:|---:|---:|---:|---:|
| bm25 +filters | 0.409 | 0.273 | 0.160 | 0.545 | 45 |
| bm25 +filters +figure | 0.727 | 0.480 | 0.309 | 0.955 | 145 |
| hybrid+rerank +filters | 0.545 | 0.428 | 0.251 | 0.591 | 781 |
| hybrid+rerank +filters +figure | 0.773 | 0.604 | 0.338 | 0.955 | 1668 |

## Breakdown for `hybrid+rerank +filters +figure` (best MRR@10)

### By period style

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| date | 9 | 0.889 | 0.649 | 0.399 |
| label | 13 | 0.692 | 0.573 | 0.296 |

### By doc type

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| annual_report | 1 | 0.000 | 0.167 | 0.000 |
| datasheet | 2 | 1.000 | 0.250 | 0.233 |
| press_release | 19 | 0.789 | 0.665 | 0.367 |

### By company

| Config | n | recall@5 | mrr@10 | ndcg@5 |
|---|---:|---:|---:|---:|
| HCLTech | 10 | 0.700 | 0.679 | 0.318 |
| Wipro | 12 | 0.833 | 0.543 | 0.355 |

### Misses for `hybrid+rerank +filters +figure` (0)

