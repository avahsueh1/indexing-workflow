# Document diversity: scifact

Gold-document coverage in top-k passages, not passage entailment. Same top-100 candidate pool and passage policy for each cap. Relative to this experiment's baseline, not the old depth-30 benchmark.

| Method | Max per document | Recall@5 | Recall@10 | All gold@10 | Distinct documents@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | none | 0.6864 | 0.7438 | 0.7267 | 8.91 |
| bm25 | 2 | 0.6864 | 0.7438 | 0.7267 | 9.00 |
| bm25 | 1 | 0.6972 | 0.7512 | 0.7333 | 10.00 |
| hybrid | none | 0.7431 | 0.8011 | 0.7833 | 8.61 |
| hybrid | 2 | 0.7431 | 0.8011 | 0.7833 | 8.71 |
| hybrid | 1 | 0.7525 | 0.8143 | 0.7967 | 10.00 |

Hard document caps can mechanically improve this document-level metric while losing useful passages from a document. Consult the separate explicit-claim evaluation and inspect real evidence before changing defaults.
