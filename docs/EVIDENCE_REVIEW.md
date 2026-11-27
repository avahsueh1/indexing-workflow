# Evidence and explanation review

This is an assistant-authored inspection of the committed notes and the retrieved passages, not an independent human evaluation. It supplements the automated offset checks. No automatic answer generator or calibrated entailment judge was run.

| Case | Supporting passages | Supported interpretation | Unsupported leap to avoid |
|---|---|---|---|
| M01: pump and recall | `fixture_incident:p000`, `fixture_maintenance:p000` **or** `fixture_maintenance:p001`, `fixture_recall:p000` | The incident concerns P-17; its maintenance record links it to batch B-9; that batch was recalled. | Claiming the manufacturing defect caused this shutdown. The maintenance note explicitly withholds that conclusion. |
| M02: changed estimates | `nasa_initial:p000`, `nasa_shape:p001` | The early report gives 32 minutes; later analysis gives a settled shortening of 33 minutes 15 seconds and describes evolution after impact. | Calling the reports a simple factual contradiction without considering time and precision. |
| M03: ambiguous ARC | `fixture_arc_research:p000`, `fixture_arc_company:p000` | Two different organizations use ARC and perform different activities. | Merging them because the abbreviation matches. |
| M04: database behavior | `sqlite_wal:p001`, `sqlite_isolation:p001` | WAL permits concurrent readers and a writer; a reader retains its starting snapshot. | Claiming WAL allows multiple concurrent writers or arbitrary network-filesystem use. |
| M05: permit disagreement | `fixture_status_a:p000`, `fixture_status_b:p000`, and `fixture_status_b:p001` | One fictional note approves operation, another rejects it, and authority is unresolved. | Selecting one as the truth based on retrieval score or graph degree. |
| N01: missing serial number | Related maintenance passages contain only a batch identifier. | The requested serial number is absent from the collection. | Answering with B-9, which is a batch ID, not a serial number. The current evidence gate fails to abstain. |

## What the returned graph paths show

- For M02, graph expansion pushes the precise numerical paragraph out of the top five because that paragraph has no explicit named entity. The original document provides context, but the paragraph-level mention graph misses it. Parent-section retrieval is a plausible next experiment.
- For M04, shared SQLite mentions bring in FTS5/JSON passages unrelated to reader isolation. This is a relevant entity but an unhelpful expansion. A relation-aware or query-aware reranker should be evaluated before promoting such neighbors.
- For the pump questions, `fixture_decoy:p001` explicitly says it does not concern P-17/B-9. Its literal mentions are real, but ranking this negative statement as evidence of an equipment connection would be misleading. Mention edges need negation-aware interpretation.
- Audit L13 merges two distinct components called Control Unit. This is a genuine identity error, despite mechanically correct text spans. Exact matching requires contextual disambiguation.

## Label correction during development

The initial M01 evidence group accepted only `fixture_maintenance:p000`. Inspection showed that `fixture_maintenance:p001` explicitly states the same P-17-to-B-9 connection and is also valid evidence. It was added as an alternative before the final report. No retrieval algorithm or query was tuned to improve the scores. All labels remain development labels; this review is a reason not to describe the evaluation as held out.

`reports/latest/RESULTS.md` contains the final rerun after that correction. The earlier progress update's all-evidence percentages preceded this gold-label correction.
