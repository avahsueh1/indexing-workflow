# Regression audit of the original 25 connections

The corrected graph was rebuilt from all MultiHop-RAG and SciFact documents with the original paragraph boundaries. The original 25 inspected passage pairs were then revisited. This is development regression testing on known failures, not a fresh estimate of graph precision.

| Check | Result |
|---|---:|
| Original correctly shared entity labels retained | 16 / 16 |
| Original faulty entity-label cases filtered or corrected | 9 / 9 |
| Original pairs still sharing at least one candidate entity | 21 / 25 |
| Original targets eligible from their single original seed under query-focused expansion | 12 / 25 |

The nine cases include one incorrect alias, one generic role, two generic concepts, one malformed name, one heading, two directions of the same fragmented biomedical identifier, and one generic statistic. `ET` no longer expands to `Date Kickoff`; the football heading is also excluded. `On Wall Street` becomes `Wall Street`. The `OH` fragment is replaced by the complete `25(OH)D` notation.

Changing an entity label does not necessarily remove a document pair. The two vitamin-D papers still share the complete compound name, although the original target passages do not answer the queried health outcome. Team names can still connect different matches. The original useful Steam Deck pair no longer qualifies from that single seed under the new query-focus rule, illustrating the recall cost of conservative filtering. Other retrieval paths may still recover it.

The 12 eligible targets are tested from one original passage seed with an unrestricted expansion-output limit. This is neither the complete three-seed retrieval pipeline nor a neural-ranking result. The new returned-path audit and frozen ablations address those questions separately.

Reproduce with `python -m benchmarks.compare_graph_audit` after downloading the two original corpora. [prior_audit_regressions.json](prior_audit_regressions.json) preserves every case, its old judgment, revised shared candidates and candidate proof.
