# Document diversity: multihop

Gold-document coverage in top-k passages, not passage entailment. Same top-100 candidate pool and passage policy for each cap. Relative to this experiment's baseline, not the old depth-30 benchmark.

| Method | Max per document | Recall@5 | Recall@10 | All gold@10 | Distinct documents@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | none | 0.6651 | 0.7918 | 0.5410 | 6.26 |
| bm25 | 2 | 0.6931 | 0.8237 | 0.5960 | 7.58 |
| bm25 | 1 | 0.7353 | 0.8634 | 0.6732 | 10.00 |
| hybrid | none | 0.6287 | 0.7627 | 0.4829 | 5.83 |
| hybrid | 2 | 0.6634 | 0.7997 | 0.5486 | 7.38 |
| hybrid | 1 | 0.7128 | 0.8530 | 0.6421 | 10.00 |

Hard document caps can mechanically improve this document-level metric while losing useful passages from a document. Consult the separate explicit-claim evaluation and inspect real evidence before changing defaults.
