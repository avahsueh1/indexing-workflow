# Measured development results

Run: 2026-11-27T18:59:36.752596+00:00

25 documents; 50 passages; 25 questions; k=5.

The corpus contains original short notes derived from public primary sources plus separately labeled fictional stress cases. These are not full source documents. This is a development benchmark authored alongside the prototype, not a held-out generalization test.

## Retrieval on answerable questions

| Method | Precision@k | Recall@k | MRR@k | nDCG@k | Evidence groups covered | All groups retrieved | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| bm25 | 0.280 | 0.671 | 0.729 | 0.652 | 0.758 | 0.700 | 0.178 |
| semantic | 0.340 | 0.833 | 0.698 | 0.708 | 0.854 | 0.700 | 0.349 |
| hybrid | 0.320 | 0.787 | 0.756 | 0.709 | 0.875 | 0.800 | 0.263 |
| graph | 0.290 | 0.662 | 0.617 | 0.540 | 0.742 | 0.600 | 0.309 |

Semantic means corpus-trained TF-IDF + truncated SVD when backend=lsi. It is not a pretrained language model. Hybrid fuses BM25 and semantic results; graph adds bounded shared-entity traversal to hybrid. A graph edge does not establish causation or agreement.

## By question category

| Method | Category | Recall@k | All evidence groups |
|---|---|---:|---:|
| bm25 | exact | 1.000 | 1.000 |
| bm25 | multi_document | 0.750 | 0.800 |
| bm25 | paraphrase | 0.500 | 0.800 |
| bm25 | theme | 0.433 | 0.200 |
| semantic | exact | 1.000 | 1.000 |
| semantic | multi_document | 0.950 | 0.800 |
| semantic | paraphrase | 0.900 | 1.000 |
| semantic | theme | 0.483 | 0.000 |
| hybrid | exact | 1.000 | 1.000 |
| hybrid | multi_document | 0.950 | 1.000 |
| hybrid | paraphrase | 0.700 | 1.000 |
| hybrid | theme | 0.500 | 0.200 |
| graph | exact | 0.800 | 0.800 |
| graph | multi_document | 0.850 | 0.800 |
| graph | paraphrase | 0.500 | 0.800 |
| graph | theme | 0.500 | 0.000 |

## Public-source notes versus synthetic fixtures

| Method | Evidence origin | Questions | Recall@k | All groups |
|---|---|---:|---:|---:|
| bm25 | source_derived_note | 15 | 0.711 | 0.733 |
| bm25 | synthetic_fixture | 5 | 0.550 | 0.600 |
| semantic | source_derived_note | 15 | 0.861 | 0.733 |
| semantic | synthetic_fixture | 5 | 0.750 | 0.600 |
| hybrid | source_derived_note | 15 | 0.800 | 0.800 |
| hybrid | synthetic_fixture | 5 | 0.750 | 0.800 |
| graph | source_derived_note | 15 | 0.589 | 0.533 |
| graph | synthetic_fixture | 5 | 0.883 | 0.800 |

## Unsupported questions and citations

| Method | Abstention recall | False abstention rate | Citation integrity | Forbidden hits |
|---|---:|---:|---:|---:|
| bm25 | 0.200 | 0.000 | 1.000 | 0 |
| semantic | 0.400 | 0.050 | 1.000 | 1 |
| hybrid | 0.200 | 0.000 | 1.000 | 1 |
| graph | 0.200 | 0.150 | 1.000 | 1 |

Abstention recall is the fraction of unanswerable questions flagged as insufficient evidence. The gate uses lexical evidence and 25% query-term coverage; it cannot reliably recognize a missing attribute or a false premise. Citation integrity checks exact offsets, text, and source URLs only. It does not measure claim entailment or factual correctness. No generated answer was evaluated.

## Audited graph connections

| Pair | Expected | Predicted | Correct |
|---|---|---|---|
| L01: nasa_impact:p000 / nasa_initial:p000 | True | True | True |
| L02: nasa_initial:p000 / nasa_shape:p001 | True | False | False |
| L03: fixture_incident:p000 / fixture_maintenance:p000 | True | True | True |
| L04: fixture_maintenance:p000 / fixture_recall:p000 | True | True | True |
| L05: fixture_status_a:p000 / fixture_status_b:p000 | True | True | True |
| L06: fixture_arc_research:p000 / fixture_arc_research:p001 | True | True | True |
| L07: fixture_arc_research:p000 / fixture_arc_company:p000 | False | False | True |
| L08: fixture_incident:p000 / fixture_decoy:p000 | False | False | True |
| L09: nasa_impact:p000 / dart_language:p000 | False | False | True |
| L10: sqlite_fts:p000 / paper_dpr:p000 | False | False | True |
| L11: fixture_recall:p000 / fixture_decoy:p000 | False | False | True |
| L12: sqlite_wal:p001 / sqlite_isolation:p001 | True | True | True |
| L13: fixture_control_pump:p000 / fixture_control_ship:p000 | False | True | False |

These hand-selected pairs diagnose entity matching. They are not a random sample of all graph edges, so audited precision is not overall graph precision. Case reasons and actual shared entities are in metrics.json.

## Graph gains and regressions

- E04: recall@k changed by -1.000 versus hybrid. Graph retrieved: nasa_impact:p000, nasa_impact:p001, fixture_maintenance:p001, nasa_shape:p000, nasa_initial:p000.
- P05: recall@k changed by -1.000 versus hybrid. Graph retrieved: sqlite_fts:p000, sqlite_fts:p001, sqlite_wal:p000, sqlite_isolation:p000, sqlite_isolation:p001.
- M02: recall@k changed by -0.500 versus hybrid. Graph retrieved: nasa_followup:p000, nasa_shape:p000, nasa_initial:p000, nasa_impact:p000, nasa_impact:p001.
- T04: recall@k changed by -0.667 versus hybrid. Graph retrieved: nasa_impact:p000, nasa_impact:p001, nasa_followup:p000, nasa_shape:p000, nasa_initial:p000.
- T05: recall@k changed by +0.667 versus hybrid. Graph retrieved: fixture_incident:p000, fixture_control_ship:p000, fixture_status_b:p000, fixture_incident:p001, fixture_maintenance:p001.

## Cost and reproducibility

Measured indexing time: 0.016945 seconds.

Paid API calls: 0. API charges: $0. LLM input/output tokens: 0. Hardware, electricity, model download bandwidth, and labor are excluded. Timings are one small warm-process run and are not a production capacity estimate.

Corpus SHA-256: `74378c706b7f675e317389236f71c5e782859c6e20c8025fad20b9d282239648`

Questions SHA-256: `2223a0268844bd0f7189b8a31298fc782d806448e0af858110738e183f0360cd`

Reproduce with `python -m indexing_workflow evaluate --out reports/reproduced`. Compare rankings/metrics, allowing runtime and floating-point differences. Gold labels are never passed to indexing or search.

## Scope and next experiments

- The offline graph uses surface forms and explicit acronym expansions. Generic names can merge incorrectly; implicit names, pronouns, and event identity can be missed.
- Corpus namespaces prevent cross-domain homonym collisions, but also block potentially useful cross-domain entity links.
- LSI cannot learn meanings absent from this tiny corpus. Run the optional pretrained encoder and evidence-validated LLM extraction before judging production semantic retrieval.
- Add a separately authored held-out question set and full documents; report public-source and synthetic results separately.
- Evaluate claim support and contradiction handling with human judgments. Preserving conflicting passages alone does not resolve a contradiction.
- Dense matrices and graph materialization are small-corpus implementations. Larger deployments need sparse/ANN indexes, background ingestion, access filtering, and incremental invalidation.
