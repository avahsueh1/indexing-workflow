# scifact measured results

Run: 2026-11-28T03:18:24.300269+00:00

5183 full documents; 9477 passages; 300 questions.

Each result is a passage (up to 160 words). Recall and all-gold coverage count unique labeled documents represented in the first k passages. Repeated passages from one document receive no extra credit. These scores do not verify that a returned passage supports the answer, and are not directly comparable to document-ranked BEIR leaderboard scores.

| Method | k | Gold-document recall | All gold documents | Novel-document nDCG | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 5 | 0.6864 | 0.6700 | 0.5974 | 2.2486 | 3.9055 |
| bm25 | 10 | 0.7438 | 0.7267 | 0.6179 | 2.2486 | 3.9055 |
| semantic | 5 | 0.1974 | 0.1833 | 0.1458 | 7.4723 | 10.0254 |
| semantic | 10 | 0.2952 | 0.2833 | 0.1785 | 7.4723 | 10.0254 |
| hybrid | 5 | 0.5146 | 0.4967 | 0.3944 | 7.3346 | 10.5275 |
| hybrid | 10 | 0.6554 | 0.6433 | 0.4420 | 7.3346 | 10.5275 |
| graph | 5 | 0.3878 | 0.3700 | 0.2386 | 8.8601 | 12.5517 |
| graph | 10 | 0.5593 | 0.5400 | 0.2943 | 8.8601 | 12.5517 |

Semantic is corpus-trained sparse TF-IDF + 64-dimensional randomized SVD, not a pretrained neural encoder. The same frozen settings are used for both corpora. Timings are one warm-process query pass; k=5 is the prefix of the same k=10 call. Semantic calls also compute BM25 for the existing abstention gate.

## Unsupported questions

| Method | Correctly declined / null | False rejection / answerable |
|---|---:|---:|
| bm25 | N/A (no labeled null queries) | 0.0033 |
| semantic | N/A (no labeled null queries) | 0.2667 |
| hybrid | N/A (no labeled null queries) | 0.0133 |
| graph | N/A (no labeled null queries) | 0.0500 |

The pre-existing gate checks lexical presence and 25% query-token coverage in the first three passages. It is not a factual verifier. Unanswerable questions are excluded from retrieval averages. SciFact's test qrels contain only queries with relevant documents; unjudged queries are not treated as unanswerable.

## Graph compared with hybrid

| k | Metric | Graph minus hybrid | Paired query bootstrap 95% interval | Wins / ties / losses |
|---|---|---:|---|---|
| 5 | document_recall | -0.1268 | [-0.1799, -0.0740] | 19 / 222 / 59 |
| 5 | all_gold_documents | -0.1267 | [-0.1800, -0.0767] | 16 / 230 / 54 |
| 10 | document_recall | -0.0961 | [-0.1422, -0.0506] | 14 / 240 / 46 |
| 10 | all_gold_documents | -0.1033 | [-0.1567, -0.0600] | 13 / 243 / 44 |

Intervals resample questions, not independent events; shared documents and related queries limit their interpretation.

## Indexing and costs

Index construction: 5.947 s. Serialization: 1.545 s. Saved index: 61.39 MiB.

| Stage | Seconds |
|---|---:|
| chunking | 0.503 |
| bm25 | 1.089 |
| semantic | 3.394 |
| graph | 0.850 |

BM25 indexing needs chunking + BM25; semantic needs chunking + semantic; hybrid needs both; graph adds the graph stage. The reported total builds all four shared components once.

Paid API calls: 0. API charges: $0. LLM tokens: 0. This excludes hardware, electricity, transfer, and labor. Mechanical citation integrity: 1.0000 over 12000 returned passages; no claim-entailment or generated-answer score is implied.

## Provenance and reproduction

BEIR-format copy from a pinned public mirror. Verified blob bytes, row counts, identifiers, and qrel references; not independently byte-compared against the original BEIR ZIP. Only qrels/test.tsv queries are scored, not all 1109 queries.

Corpus fingerprint: `d15a66996d09bbbf6d6a1199bf0ee7d7b89a301ff78ec7395a5bf46682ca05c6`

Run `python -m indexing_workflow.benchmarks download --dataset scifact` then `python -m indexing_workflow.benchmarks run --dataset scifact --out reports/reproduced-benchmarks` from the repo root.

Raw corpus and gold files remain separate under data/raw (ignored by Git). Only normalized documents, vectors, metadata and mention graph are saved inside the index. The compact graph omits quadratic passage-pair materialization; incidence lists retain traversal information. Full per-question metrics, category breakdowns and prediction IDs accompany this report.
