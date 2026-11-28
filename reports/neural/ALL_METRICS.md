# All measured configurations

These 42 rows cover seven methods, two passage policies and three corpora. Percentages are document coverage within top-k passages, averaged over answerable queries. All-gold relevance coverage on SciFact/NFCorpus is not necessarily a requirement to retrieve every document to answer. See [interpretation, corpus ceilings and limitations](RESULTS.md).

| Dataset / policy | Method | Recall@5 | Recall@10 | All gold@5 | All gold@10 | Median query ms |
|---|---|---:|---:|---:|---:|---:|
| MultiHop-RAG / paragraph | bm25 | 60.93% | 73.29% | 30.73% | 45.94% | 4.51 |
| MultiHop-RAG / paragraph | dense | 54.97% | 68.46% | 23.24% | 37.43% | 39.61 |
| MultiHop-RAG / paragraph | hybrid | 62.87% | 75.24% | 31.49% | 47.49% | 39.03 |
| MultiHop-RAG / paragraph | legacy_graph | 45.93% | 67.53% | 14.37% | 35.39% | 42.38 |
| MultiHop-RAG / paragraph | hybrid_rerank | 55.50% | 70.05% | 20.84% | 38.67% | 739.69 |
| MultiHop-RAG / paragraph | filtered_graph_rerank | 55.47% | 70.39% | 20.84% | 38.80% | 766.94 |
| MultiHop-RAG / paragraph | event_graph_rerank | 55.51% | 70.35% | 20.84% | 38.76% | 767.37 |
| MultiHop-RAG / packed | bm25 | 66.51% | 79.18% | 36.23% | 54.10% | 2.31 |
| MultiHop-RAG / packed | dense | 54.33% | 66.66% | 22.62% | 37.65% | 33.26 |
| MultiHop-RAG / packed | hybrid | 63.10% | 76.44% | 31.97% | 49.49% | 33.61 |
| MultiHop-RAG / packed | legacy_graph | 43.68% | 67.69% | 13.13% | 36.32% | 40.03 |
| MultiHop-RAG / packed | hybrid_rerank | 57.15% | 72.70% | 23.28% | 42.35% | 1030.99 |
| MultiHop-RAG / packed | filtered_graph_rerank | 57.18% | 72.88% | 23.41% | 43.06% | 1029.10 |
| MultiHop-RAG / packed | event_graph_rerank | 57.19% | 72.93% | 23.41% | 43.02% | 1027.97 |
| SciFact / paragraph | bm25 | 68.64% | 74.38% | 67.00% | 72.67% | 1.53 |
| SciFact / paragraph | dense | 75.58% | 80.69% | 73.00% | 78.67% | 23.00 |
| SciFact / paragraph | hybrid | 75.74% | 81.93% | 73.67% | 80.33% | 22.48 |
| SciFact / paragraph | legacy_graph | 58.73% | 74.96% | 56.67% | 73.33% | 25.53 |
| SciFact / paragraph | hybrid_rerank | 75.08% | 82.08% | 72.33% | 79.67% | 1000.55 |
| SciFact / paragraph | filtered_graph_rerank | 75.83% | 81.01% | 73.67% | 79.00% | 1001.12 |
| SciFact / paragraph | event_graph_rerank | 75.50% | 80.68% | 73.33% | 78.67% | 1001.61 |
| SciFact / packed | bm25 | 68.64% | 74.38% | 67.00% | 72.67% | 1.95 |
| SciFact / packed | dense | 75.58% | 80.69% | 73.00% | 78.67% | 27.19 |
| SciFact / packed | hybrid | 75.74% | 81.93% | 73.67% | 80.33% | 26.76 |
| SciFact / packed | legacy_graph | 58.73% | 74.96% | 56.67% | 73.33% | 31.45 |
| SciFact / packed | hybrid_rerank | 75.08% | 82.08% | 72.33% | 79.67% | 1194.67 |
| SciFact / packed | filtered_graph_rerank | 75.83% | 81.01% | 73.67% | 79.00% | 1188.02 |
| SciFact / packed | event_graph_rerank | 75.50% | 80.68% | 73.33% | 78.67% | 1209.51 |
| NFCorpus / paragraph | bm25 | 11.11% | 13.14% | 3.41% | 3.72% | 0.99 |
| NFCorpus / paragraph | dense | 12.23% | 15.57% | 3.41% | 4.02% | 26.70 |
| NFCorpus / paragraph | hybrid | 13.11% | 16.01% | 4.02% | 4.33% | 26.43 |
| NFCorpus / paragraph | legacy_graph | 10.66% | 14.39% | 3.41% | 4.02% | 27.74 |
| NFCorpus / paragraph | hybrid_rerank | 13.63% | 16.57% | 4.33% | 4.95% | 1016.89 |
| NFCorpus / paragraph | filtered_graph_rerank | 13.41% | 16.24% | 4.02% | 4.64% | 1052.11 |
| NFCorpus / paragraph | event_graph_rerank | 13.41% | 16.22% | 4.02% | 4.64% | 1054.01 |
| NFCorpus / packed | bm25 | 11.11% | 13.14% | 3.41% | 3.72% | 0.50 |
| NFCorpus / packed | dense | 12.23% | 15.57% | 3.41% | 4.02% | 14.50 |
| NFCorpus / packed | hybrid | 13.11% | 16.01% | 4.02% | 4.33% | 14.36 |
| NFCorpus / packed | legacy_graph | 10.66% | 14.39% | 3.41% | 4.02% | 15.43 |
| NFCorpus / packed | hybrid_rerank | 13.63% | 16.61% | 4.33% | 4.95% | 820.86 |
| NFCorpus / packed | filtered_graph_rerank | 13.41% | 16.25% | 4.02% | 4.64% | 870.39 |
| NFCorpus / packed | event_graph_rerank | 13.41% | 16.24% | 4.02% | 4.64% | 851.97 |

## Paired method comparisons

Adding a reranker compares hybrid_rerank with hybrid. Adding a graph compares that graph variant with hybrid_rerank, with the same 20-candidate budget. Intervals are descriptive query-bootstrap intervals, not independent story-level guarantees.

| Dataset / policy | Change | Recall@10 delta, percentage points | Query-bootstrap 95% interval |
|---|---|---:|---:|
| multihop / paragraph | Add reranker | -5.19 | [-6.13, -4.25] |
| multihop / paragraph | Add filtered graph | 0.34 | [-0.33, 0.97] |
| multihop / paragraph | Add event graph | 0.30 | [-0.37, 0.95] |
| multihop / packed | Add reranker | -3.74 | [-4.69, -2.80] |
| multihop / packed | Add filtered graph | 0.18 | [-0.48, 0.85] |
| multihop / packed | Add event graph | 0.23 | [-0.44, 0.90] |
| scifact / paragraph | Add reranker | 0.15 | [-2.42, 2.75] |
| scifact / paragraph | Add filtered graph | -1.07 | [-3.23, 0.83] |
| scifact / paragraph | Add event graph | -1.40 | [-3.57, 0.60] |
| scifact / packed | Add reranker | 0.15 | [-2.42, 2.75] |
| scifact / packed | Add filtered graph | -1.07 | [-3.23, 0.83] |
| scifact / packed | Add event graph | -1.40 | [-3.57, 0.60] |
| nfcorpus / paragraph | Add reranker | 0.56 | [-0.36, 1.59] |
| nfcorpus / paragraph | Add filtered graph | -0.33 | [-1.11, 0.17] |
| nfcorpus / paragraph | Add event graph | -0.34 | [-1.13, 0.16] |
| nfcorpus / packed | Add reranker | 0.60 | [-0.34, 1.64] |
| nfcorpus / packed | Add filtered graph | -0.36 | [-1.14, 0.14] |
| nfcorpus / packed | Add event graph | -0.37 | [-1.15, 0.11] |

## Unsupported-question gate on MultiHop-RAG

The gate does not generate answers. Passing it does not establish support. SciFact/NFCorpus test qrels lack labeled null questions.

| Passage policy | Method | Null questions declined (of 301) | Answerable questions wrongly declined (of 2,255) |
|---|---|---:|---:|
| paragraph | bm25 | 64 (21.3%) | 188 (8.3%) |
| paragraph | dense | 274 (91.0%) | 620 (27.5%) |
| paragraph | hybrid | 151 (50.2%) | 274 (12.2%) |
| paragraph | legacy_graph | 244 (81.1%) | 757 (33.6%) |
| paragraph | hybrid_rerank | 182 (60.5%) | 441 (19.6%) |
| paragraph | filtered_graph_rerank | 181 (60.1%) | 419 (18.6%) |
| paragraph | event_graph_rerank | 180 (59.8%) | 419 (18.6%) |
| packed | bm25 | 6 (2.0%) | 25 (1.1%) |
| packed | dense | 218 (72.4%) | 329 (14.6%) |
| packed | hybrid | 46 (15.3%) | 78 (3.5%) |
| packed | legacy_graph | 166 (55.1%) | 367 (16.3%) |
| packed | hybrid_rerank | 58 (19.3%) | 163 (7.2%) |
| packed | filtered_graph_rerank | 59 (19.6%) | 164 (7.3%) |
| packed | event_graph_rerank | 59 (19.6%) | 163 (7.2%) |

