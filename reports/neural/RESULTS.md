# Pretrained retrieval and graph experiment

The tested graph expansions do not justify becoming the default search path. Keep keyword and pretrained hybrid search as selectable baselines, and use graph links as explicitly provisional exploration aids.

This is a completed comparison of **seven methods × two passage policies × three corpora**. All 609 MultiHop-RAG articles, 5,183 SciFact abstracts and 3,633 NFCorpus documents are indexed. Questions, answers and evidence labels remain outside every index. The protocol and model revisions were frozen before these scores were inspected.

## Decision

- **News:** packed BM25 is the strongest tested retrieval configuration. It retrieves 79.18% of labeled documents in the first ten passages, versus 73.29% for paragraph BM25. All required documents appear for 54.10% of answerable questions, versus 45.94% before packing.
- **SciFact:** pretrained hybrid retrieval is a useful improvement over BM25: 81.93% versus 74.38% document recall@10. Reranking reaches 82.08%, but that small change is uncertain, reduces top-five recall and costs substantially more query time. Both passage policies give identical aggregate scores.
- **NFCorpus:** hybrid reaches 16.01% recall@10 versus BM25's 13.14%; packed hybrid reranking reaches 16.61%. Its +0.60 percentage-point change over hybrid has a query-bootstrap interval spanning zero. This collection was new to this project; that does not imply it was absent from the pretrained models' training data.
- **Graph:** compare filtered/event graph reranking with the same hybrid reranker, not only with the weaker legacy graph. News gains are small and uncertain; SciFact and NFCorpus do not show a consistent gain.
- **Answering:** keep the interface focused on cited evidence candidates. The lexical abstention rule is not dependable enough for automatic unsupported-question decisions. No answer generator or factual-support classifier is implemented.

These are corpus-specific findings, not a universal recommendation for all languages or document formats. Models and extraction rules are English-oriented.

## How to read the numbers

Recall is the mean fraction of each answerable query's labeled documents appearing in the first five or ten **passages**. Repeated passages from one document consume result slots but do not earn repeated credit. A relevant document hit does not show that the retrieved passage supports the question. The separate connection review checks actual passages.

MultiHop-RAG's all-gold metric measures retrieval of every document labeled as required for a connection. SciFact and NFCorpus qrels measure relevance; their full sets of relevant documents are not necessarily jointly required reasoning evidence. These are not official document-ranked BEIR scores.

## Document recall in the first ten passages

| Dataset / policy | BM25 | Dense | Hybrid | Legacy graph | Hybrid + rerank | Filtered graph + rerank | Event graph + rerank |
|---|---:|---:|---:|---:|---:|---:|---:|
| [MultiHop-RAG / paragraph](multihop/paragraph/RESULTS.md) | 73.29% | 68.46% | 75.24% | 67.53% | 70.05% | 70.39% | 70.35% |
| [MultiHop-RAG / packed](multihop/packed/RESULTS.md) | 79.18% | 66.66% | 76.44% | 67.69% | 72.70% | 72.88% | 72.93% |
| [SciFact / paragraph](scifact/paragraph/RESULTS.md) | 74.38% | 80.69% | 81.93% | 74.96% | 82.08% | 81.01% | 80.68% |
| [SciFact / packed](scifact/packed/RESULTS.md) | 74.38% | 80.69% | 81.93% | 74.96% | 82.08% | 81.01% | 80.68% |
| [NFCorpus / paragraph](nfcorpus/paragraph/RESULTS.md) | 13.14% | 15.57% | 16.01% | 14.39% | 16.57% | 16.24% | 16.22% |
| [NFCorpus / packed](nfcorpus/packed/RESULTS.md) | 13.14% | 15.57% | 16.01% | 14.39% | 16.61% | 16.25% | 16.24% |

See [all 42 configurations](ALL_METRICS.md) for recall@5/@10, all-gold coverage@5/@10, standalone query timings, paired comparisons and every abstention result.

Packing improves news BM25 recall@10 by **5.90 percentage points** (query-bootstrap interval **[5.03, 6.73]**) and all-required-document coverage by **8.16 points [6.65, 9.62]**. There are 415 query-level recall wins, 1,726 ties and 114 losses. The news index shrinks from 29,024 to 8,450 passages. Packing does not improve any SciFact aggregate retrieval score. On NFCorpus it changes the hybrid-rerank top-ten recall for only one query. Full [passage-policy comparisons](chunk_comparisons.json) retain every method and cutoff.

NFCorpus has a median of **16** relevant documents per query, a mean of **38.19**, and a maximum of **475**. Even ideal distinct-document retrieval cannot exceed **46.24% mean recall@5** or **61.46% mean recall@10** under these labels; only **39.94%** of its queries can possibly retrieve all relevant documents in ten slots. See [evaluation scope](evaluation_scope.json). BM25 returns fewer than ten matches for 79 NFCorpus queries in each mode, including 25 with zero matches. These shorter rankings were independently recomputed, not padded with arbitrary zero-score documents. Every method uses the same upper result limit.

## Unsupported questions

On MultiHop-RAG, packed BM25 declines **6/301 (2.0%)** labeled unsupported questions and wrongly declines **25/2,255 (1.1%)** answerable ones. Thus **295 unsupported questions pass the gate**. Paragraph dense search declines 274/301 unsupported questions, but also rejects 620/2,255 answerable questions. A high decline rate alone is not a successful answer policy.

The gate requires lexical presence and 25% query-token coverage in the first three passages. Longer passages can contain more query words without supplying the required facts. These are gate decisions, not generated-answer accuracy. SciFact/NFCorpus test qrels contain no labeled null queries, so unsupported-question recall cannot be measured there. [All gate outcomes](ALL_METRICS.md#unsupported-question-gate-on-multihop-rag) are preserved.

## Review of 25 actual returned connections

The assistant inspected **25 passage pairs from 22 queries**: 15 news and 10 SciFact cases, including ten event-candidate paths. The target contained directly relevant evidence for at least one query clause in **7 cases**, partial context in **5**, and no supporting evidence in **13**. Only **2 selected pairs** by themselves answer or refute the complete question. This does not score the rest of each query's result list.

The review distinguishes correct entity identity from useful evidence and from event identity. Failures include a cricket/rugby World Cup collision, UPDATE and N-terminal fragments treated as entities, publisher metadata linking unrelated stories, action words inside scientific names, and a five-word tail that names an entity without explaining anything about the requested claim. A correct Dodgers/Ohtani connection corroborates a contract but still lacks the other player's contract needed for the comparison.

Read the [case-by-case audit](CONNECTION_REVIEW.md), [structured annotations](connection_review.json) and [source spans](review_spans.json). The sample is stratified and partly dependent, and the reviewer is an assistant, not an independent human annotator. It is not a corpus-wide precision estimate. The [prior known-case regression audit](PRIOR_AUDIT.md) and [event extraction notes](EVENT_EXTRACTION_NOTES.md) are separate development evidence.

## Time and cost

| Dataset / policy | Passages | Index seconds | Evaluation seconds | Saved index MiB |
|---|---:|---:|---:|---:|
| MultiHop-RAG / paragraph | 29024 | 626.4 | 2760.5 | 65.5 |
| MultiHop-RAG / packed | 8450 | 642.1 | 3261.8 | 28.2 |
| SciFact / paragraph | 9477 | 849.7 | 427.7 | 33.1 |
| SciFact / packed | 9477 | 955.0 | 485.0 | 33.1 |
| NFCorpus / paragraph | 7044 | 701.1 | 424.1 | 24.5 |
| NFCorpus / packed | 7044 | 575.1 | 353.4 | 24.5 |

The six complete index builds total **72.5 minutes** and evaluations **128.5 minutes** of measured process wall time summed across jobs. These are full comparison indexes containing embeddings and both graphs, not the cost of a BM25-only index. Model loading, dependency installation, validation and source downloads are outside these stage totals.

Standalone median queries were about **2.3 ms** for packed news BM25, **33.6 ms** for packed news hybrid and **1,031 ms** for packed news hybrid reranking. On paragraph SciFact, hybrid took **22.5 ms** versus **1,001 ms** with reranking. Packed NFCorpus hybrid took **14.4 ms** versus **821 ms** with reranking. Each latency sample uses only the first ten queries with models already loaded; it is not a production tail-latency benchmark. Different hosted runners explain some timing variation, so cross-job timing is approximate. Exhaustive evaluation shares query encodings and duplicate reranker pairs; the standalone timings do not use those query caches.

**Paid model API calls: 0; model API charges: $0.** This does not include GitHub Actions/CPU billing, electricity, downloads or development/review labor. No dollar total for those resources was measured. Runtime package versions and individual stage timings are preserved in each metrics file.

## Validation

[Collection run 46111525782](https://github.com/avahsueh1/indexing-workflow/actions/runs/46111525782) successfully checked **44,506 rankings, 89,012 metric rows, 443,862 returned passages and 107,979 graph paths**. It independently rebuilt passages from pinned source documents, recomputed every reported per-query relevance score using gold labels, reproduced every BM25 ranking, and verified all 25 sampled source pairs. [validation.json](validation.json) records the checks and short-result cases.

Source-offset and extracted-mention agreement do not prove factual support, entity disambiguation or event identity. Those limits are why the separate review is retained. The code also passes 31 tests and compilation checks on Python 3.10 and 3.12.

## Experimental controls

BGE-small-en-v1.5 supplies pinned pretrained embeddings; cross-encoder/ms-marco-MiniLM-L-6-v2 supplies relevance scores. Hybrid uses reciprocal rank fusion. All reranked variants use the same 20-candidate budget. The graph expands three hybrid seeds by one hop with document-hub filtering and query-focus checks. Event boosts depend on co-mentioned entities and lexical action categories, not established event identity.

Paragraph mode retains windows of at most 160 words within blank-line blocks. Packed mode joins adjacent source spans within a document, with the same 160-word maximum plus a 400-encoder-token cap. Therefore packing also changes token-boundary handling. No passage was truncated by the embedding model in these runs. Cross-encoder pair truncation was not measured and remains a limitation.

All frozen variants are reported; none was retuned after seeing NFCorpus scores. Query bootstrap intervals use 2,000 resamples with seed 42. They describe this query set: related questions share documents/stories, so they do not establish independent story-level generalization or account for choosing among many configurations.

## Reproduction and provenance

See [the workflow guide](../../docs/NEURAL_WORKFLOW.md) for installation and index/query/story commands and [the frozen protocol](../../benchmarks/neural_run.json) for exact model revisions and settings. Full rankings and per-question metrics are compressed beside each dataset report. Raw corpora, full quoted review contexts and saved embeddings are not committed.

The source benchmark ran at commit `4a26afdd3c80a46e437e552c83d2dc8676bf3808` in [GitHub Actions run 46105390291](https://github.com/avahsueh1/indexing-workflow/actions/runs/46105390291). Protocol SHA-256: `159f05cb7431bdef9f1520c95c7a69b8779e48e4612a72d3422eec58f50b9e83`. Later collection/reporting changes and CLI citation formatting do not alter the frozen rankings.

The source manifests record URLs, checksums and licenses. The MultiHop question revision is the updated 2,556-question release. NFCorpus uses the official BEIR archive and verifies its published MD5 before extraction. SciFact uses the pinned public BEIR-format mirror documented in the manifest.

## What should happen next

1. Add document diversity within the result budget, then test whether it improves retrieval of all required news documents. Duplicate passages currently consume slots.
2. Create a separate held-out set of passage-level support and unsupported questions. Evaluate a support verifier and evidence-completeness check, including false rejection, before adding generated answers.
3. Improve entity typing and event roles using the documented failures. Keep entity identity, action participants, modality and event identity separate; re-evaluate on new cases instead of reporting the repaired cases as fresh precision.
4. Have a second reviewer independently label the saved 25 cases and resolve disagreements. Then evaluate a fresh domain with its ingestion requirements and language covered.

HotpotQA was not run here. Its ten-paragraph distractor setting is a different retrieval problem from searching full Wikipedia; any future experiment must name the setting explicitly.
