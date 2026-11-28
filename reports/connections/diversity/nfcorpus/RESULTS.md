# Document diversity: nfcorpus

Gold-document coverage in top-k passages, not passage entailment. Same top-100 candidate pool and passage policy for each cap. Relative to this experiment's baseline, not the old depth-30 benchmark.

| Method | Max per document | Recall@5 | Recall@10 | All gold@10 | Distinct documents@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | none | 0.1111 | 0.1314 | 0.0372 | 7.11 |
| bm25 | 2 | 0.1112 | 0.1316 | 0.0372 | 7.15 |
| bm25 | 1 | 0.1153 | 0.1387 | 0.0402 | 8.05 |
| hybrid | none | 0.1280 | 0.1579 | 0.0433 | 8.78 |
| hybrid | 2 | 0.1284 | 0.1582 | 0.0433 | 8.82 |
| hybrid | 1 | 0.1339 | 0.1680 | 0.0464 | 10.00 |

Hard document caps can mechanically improve this document-level metric while losing useful passages from a document. Consult the separate explicit-claim evaluation and inspect real evidence before changing defaults.
