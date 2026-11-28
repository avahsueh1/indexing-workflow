# multihop measured results

Run: 2026-11-28T03:18:07.234529+00:00

609 full documents; 29024 passages; 2556 questions.

Each result is a passage (up to 160 words). Recall and all-gold coverage count unique labeled documents represented in the first k passages. Repeated passages from one document receive no extra credit. These scores do not verify that a returned passage supports the answer, and are not directly comparable to document-ranked BEIR leaderboard scores.

| Method | k | Gold-document recall | All gold documents | Novel-document nDCG | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 5 | 0.6093 | 0.3073 | 0.5983 | 15.7442 | 34.8461 |
| bm25 | 10 | 0.7329 | 0.4594 | 0.6525 | 15.7442 | 34.8461 |
| semantic | 5 | 0.1622 | 0.0262 | 0.1441 | 60.1670 | 112.5935 |
| semantic | 10 | 0.2422 | 0.0572 | 0.1789 | 60.1670 | 112.5935 |
| hybrid | 5 | 0.4516 | 0.1415 | 0.3939 | 60.4121 | 114.3351 |
| hybrid | 10 | 0.6389 | 0.3379 | 0.4743 | 60.4121 | 114.3351 |
| graph | 5 | 0.3801 | 0.0914 | 0.3249 | 61.1691 | 118.8686 |
| graph | 10 | 0.5846 | 0.2683 | 0.4128 | 61.1691 | 118.8686 |

Semantic is corpus-trained sparse TF-IDF + 64-dimensional randomized SVD, not a pretrained neural encoder. The same frozen settings are used for both corpora. Timings are one warm-process query pass; k=5 is the prefix of the same k=10 call. Semantic calls also compute BM25 for the existing abstention gate.

## Unsupported questions

| Method | Correctly declined / null | False rejection / answerable |
|---|---:|---:|
| bm25 | 0.2126 | 0.0834 |
| semantic | 0.9402 | 0.7920 |
| hybrid | 0.4784 | 0.1978 |
| graph | 0.7508 | 0.3863 |

The pre-existing gate checks lexical presence and 25% query-token coverage in the first three passages. It is not a factual verifier. Unanswerable questions are excluded from retrieval averages. SciFact's test qrels contain only queries with relevant documents; unjudged queries are not treated as unanswerable.

## Graph compared with hybrid

| k | Metric | Graph minus hybrid | Paired query bootstrap 95% interval | Wins / ties / losses |
|---|---|---:|---|---|
| 5 | document_recall | -0.0715 | [-0.0851, -0.0585] | 381 / 1171 / 703 |
| 5 | all_gold_documents | -0.0501 | [-0.0647, -0.0359] | 88 / 1966 / 201 |
| 10 | document_recall | -0.0543 | [-0.0669, -0.0425] | 345 / 1308 / 602 |
| 10 | all_gold_documents | -0.0696 | [-0.0882, -0.0505] | 160 / 1778 / 317 |

Intervals resample questions, not independent events; shared documents and related queries limit their interpretation.

## Indexing and costs

Index construction: 8.235 s. Serialization: 2.219 s. Saved index: 74.52 MiB.

| Stage | Seconds |
|---|---:|
| chunking | 0.467 |
| bm25 | 1.387 |
| semantic | 5.226 |
| graph | 1.055 |

BM25 indexing needs chunking + BM25; semantic needs chunking + semantic; hybrid needs both; graph adds the graph stage. The reported total builds all four shared components once.

Paid API calls: 0. API charges: $0. LLM tokens: 0. This excludes hardware, electricity, transfer, and labor. Mechanical citation integrity: 1.0000 over 102240 returned passages; no claim-entailment or generated-answer score is implied.

## Provenance and reproduction

Official author repository historical non-LFS blobs. SHA-256 values match the later release's LFS pointers, including the updated question file.

Corpus fingerprint: `dd4fc69e6102045f3638cea49391e7807dd8d6c2a057e091bea1faf73445f37c`

Run `python -m indexing_workflow.benchmarks download --dataset multihop` then `python -m indexing_workflow.benchmarks run --dataset multihop --out reports/reproduced-benchmarks` from the repo root.

Raw corpus and gold files remain separate under data/raw (ignored by Git). Only normalized documents, vectors, metadata and mention graph are saved inside the index. The compact graph omits quadratic passage-pair materialization; incidence lists retain traversal information. Full per-question metrics, category breakdowns and prediction IDs accompany this report.
