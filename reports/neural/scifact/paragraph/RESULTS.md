# scifact / paragraph

5183 documents; 9477 passages; 300 queries.

Document recall counts unique gold documents within the first k passages. It does not verify passage support. NFCorpus labels relevant documents, not a jointly required evidence set; this is not official BEIR document-ranked scoring.

| Method | Recall@5 | Recall@10 | All gold@10 | Null rejection | False rejection | Median standalone ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0.6864 | 0.7438 | 0.7267 | N/A | 0.0033 | 1.53 |
| dense | 0.7558 | 0.8069 | 0.7867 | N/A | 0.0567 | 23.00 |
| hybrid | 0.7574 | 0.8193 | 0.8033 | N/A | 0.0133 | 22.48 |
| legacy_graph | 0.5873 | 0.7496 | 0.7333 | N/A | 0.0700 | 25.53 |
| hybrid_rerank | 0.7508 | 0.8208 | 0.7967 | N/A | 0.0167 | 1000.55 |
| filtered_graph_rerank | 0.7583 | 0.8101 | 0.7900 | N/A | 0.0167 | 1001.12 |
| event_graph_rerank | 0.7550 | 0.8068 | 0.7867 | N/A | 0.0167 | 1001.61 |

Timing replays the first 10 dataset questions per method without a query embedding or reranker score cache. Model loading and index building are excluded. Exhaustive evaluation shares encodings and reranker pairs across methods; its wall time must not be interpreted as standalone latency.

Index construction: 849.72s. Model loading: 5.08s. Evaluation: 427.66s. Index size: 33.13 MiB.

Zero paid API calls. Hardware/CI, downloads and labor are excluded from API cost. See metrics.json for frozen settings, model revisions, stage costs, paired comparisons and runtime packages.

The unchanged abstention heuristic measures lexical coverage, not factual support. Reranker logits are relevance scores, not probabilities. Graph events and shared mentions are review candidates, not validated identity, causality or contradictions.

MultiHop-RAG and SciFact are development diagnostics. NFCorpus was not used for tuning this experiment, but absence from pretrained-model training data is not established. Bootstrap intervals resample dependent questions and are descriptive, not independent-event confidence guarantees.
