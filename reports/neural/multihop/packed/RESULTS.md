# multihop / packed

609 documents; 8450 passages; 2556 queries.

Document recall counts unique gold documents within the first k passages. It does not verify passage support. NFCorpus labels relevant documents, not a jointly required evidence set; this is not official BEIR document-ranked scoring.

| Method | Recall@5 | Recall@10 | All gold@10 | Null rejection | False rejection | Median standalone ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0.6651 | 0.7918 | 0.5410 | 0.0199 | 0.0111 | 2.31 |
| dense | 0.5433 | 0.6666 | 0.3765 | 0.7243 | 0.1459 | 33.26 |
| hybrid | 0.6310 | 0.7644 | 0.4949 | 0.1528 | 0.0346 | 33.61 |
| legacy_graph | 0.4368 | 0.6769 | 0.3632 | 0.5515 | 0.1627 | 40.03 |
| hybrid_rerank | 0.5715 | 0.7270 | 0.4235 | 0.1927 | 0.0723 | 1030.99 |
| filtered_graph_rerank | 0.5718 | 0.7288 | 0.4306 | 0.1960 | 0.0727 | 1029.10 |
| event_graph_rerank | 0.5719 | 0.7293 | 0.4302 | 0.1960 | 0.0723 | 1027.97 |

Timing replays the first 10 dataset questions per method without a query embedding or reranker score cache. Model loading and index building are excluded. Exhaustive evaluation shares encodings and reranker pairs across methods; its wall time must not be interpreted as standalone latency.

Index construction: 642.12s. Model loading: 7.14s. Evaluation: 3261.81s. Index size: 28.18 MiB.

Zero paid API calls. Hardware/CI, downloads and labor are excluded from API cost. See metrics.json for frozen settings, model revisions, stage costs, paired comparisons and runtime packages.

The unchanged abstention heuristic measures lexical coverage, not factual support. Reranker logits are relevance scores, not probabilities. Graph events and shared mentions are review candidates, not validated identity, causality or contradictions.

MultiHop-RAG and SciFact are development diagnostics. NFCorpus was not used for tuning this experiment, but absence from pretrained-model training data is not established. Bootstrap intervals resample dependent questions and are descriptive, not independent-event confidence guarantees.
