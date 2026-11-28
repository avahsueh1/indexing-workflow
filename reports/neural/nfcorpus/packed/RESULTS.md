# nfcorpus / packed

3633 documents; 7044 passages; 323 queries.

Document recall counts unique gold documents within the first k passages. It does not verify passage support. NFCorpus labels relevant documents, not a jointly required evidence set; this is not official BEIR document-ranked scoring.

| Method | Recall@5 | Recall@10 | All gold@10 | Null rejection | False rejection | Median standalone ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0.1111 | 0.1314 | 0.0372 | N/A | 0.0774 | 0.50 |
| dense | 0.1223 | 0.1557 | 0.0402 | N/A | 0.1889 | 14.50 |
| hybrid | 0.1311 | 0.1601 | 0.0433 | N/A | 0.0836 | 14.36 |
| legacy_graph | 0.1066 | 0.1439 | 0.0402 | N/A | 0.1022 | 15.43 |
| hybrid_rerank | 0.1363 | 0.1661 | 0.0495 | N/A | 0.0898 | 820.86 |
| filtered_graph_rerank | 0.1341 | 0.1625 | 0.0464 | N/A | 0.0929 | 870.39 |
| event_graph_rerank | 0.1341 | 0.1624 | 0.0464 | N/A | 0.0929 | 851.97 |

Timing replays the first 10 dataset questions per method without a query embedding or reranker score cache. Model loading and index building are excluded. Exhaustive evaluation shares encodings and reranker pairs across methods; its wall time must not be interpreted as standalone latency.

Index construction: 575.09s. Model loading: 5.05s. Evaluation: 353.39s. Index size: 24.55 MiB.

Zero paid API calls. Hardware/CI, downloads and labor are excluded from API cost. See metrics.json for frozen settings, model revisions, stage costs, paired comparisons and runtime packages.

The unchanged abstention heuristic measures lexical coverage, not factual support. Reranker logits are relevance scores, not probabilities. Graph events and shared mentions are review candidates, not validated identity, causality or contradictions.

MultiHop-RAG and SciFact are development diagnostics. NFCorpus was not used for tuning this experiment, but absence from pretrained-model training data is not established. Bootstrap intervals resample dependent questions and are descriptive, not independent-event confidence guarantees.
