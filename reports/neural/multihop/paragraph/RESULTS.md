# multihop / paragraph

609 documents; 29024 passages; 2556 queries.

Document recall counts unique gold documents within the first k passages. It does not verify passage support. NFCorpus labels relevant documents, not a jointly required evidence set; this is not official BEIR document-ranked scoring.

| Method | Recall@5 | Recall@10 | All gold@10 | Null rejection | False rejection | Median standalone ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0.6093 | 0.7329 | 0.4594 | 0.2126 | 0.0834 | 4.51 |
| dense | 0.5497 | 0.6846 | 0.3743 | 0.9103 | 0.2749 | 39.61 |
| hybrid | 0.6287 | 0.7524 | 0.4749 | 0.5017 | 0.1215 | 39.03 |
| legacy_graph | 0.4593 | 0.6753 | 0.3539 | 0.8106 | 0.3357 | 42.38 |
| hybrid_rerank | 0.5550 | 0.7005 | 0.3867 | 0.6047 | 0.1956 | 739.69 |
| filtered_graph_rerank | 0.5547 | 0.7039 | 0.3880 | 0.6013 | 0.1858 | 766.94 |
| event_graph_rerank | 0.5551 | 0.7035 | 0.3876 | 0.5980 | 0.1858 | 767.37 |

Timing replays the first 10 dataset questions per method without a query embedding or reranker score cache. Model loading and index building are excluded. Exhaustive evaluation shares encodings and reranker pairs across methods; its wall time must not be interpreted as standalone latency.

Index construction: 626.43s. Model loading: 7.52s. Evaluation: 2760.50s. Index size: 65.48 MiB.

Zero paid API calls. Hardware/CI, downloads and labor are excluded from API cost. See metrics.json for frozen settings, model revisions, stage costs, paired comparisons and runtime packages.

The unchanged abstention heuristic measures lexical coverage, not factual support. Reranker logits are relevance scores, not probabilities. Graph events and shared mentions are review candidates, not validated identity, causality or contradictions.

MultiHop-RAG and SciFact are development diagnostics. NFCorpus was not used for tuning this experiment, but absence from pretrained-model training data is not established. Bootstrap intervals resample dependent questions and are descriptive, not independent-event confidence guarantees.
