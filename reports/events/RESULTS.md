# Event-aware checker: measured comparison

**Keep this checker experimental.** Participant/action guards suppress misleading relationships, but their recall is too low to replace the original checker. On the 18 new held-out cases, the event checker accepts just one correct statement and no cross-document relationship. Its absence of incorrect assertions mostly reflects abstention, not a solved connection problem.

The practical default remains cited retrieval with human inspection. Both legacy and new NLI assessments are optional. The existing search methods and previous MultiHop-RAG/SciFact/NFCorpus results remain unchanged.

## What was completed

- Added English dependency-based actor, action, target, date, version, negation and condition candidates, with exact source spans.
- Added sentence-only and guarded sentence checkers behind --checker sentence and --checker events in the CLI/browser demo.
- Collected 18 complete extracted public documents: six NASA articles, six ACL papers (84 PDF pages in total), and six Python/SQLite documentation pages. The collection contains 87,945 extracted words and 636 indexed passages.
- Froze 36 assistant-provisional questions and evidence labels outside the index; compared three checkers with identical retrieval.
- Re-ran all 50 previous cases as observed regression cases, not fresh held-out evidence.
- Inspected 25 new returned candidates as the assistant and prepared a separate blind independent-review packet.
- Preserved predictions, timings, source hashes, citation validation, review sheets and reproducible commands.

**Independent human review is pending.** There are zero completed human judgments. The new labels and this assistant inspection do not constitute independent validation.

## Protocol and provenance

Baseline commit: 9322a5ff4c2a9516af8488e856c6d1e7bcad3a97. Frozen model evaluation source: [9ac14a8](https://github.com/avahsueh1/indexing-workflow/commit/9ac14a898d28692adbb3ceae2f59b8913ca21e7f). [Evaluation run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46201450019) passed. Later commits add reporting, review material and arithmetic checks; model settings were not tuned after these outcomes.

All methods use the same full document index, BM25 candidate depth 100, at most 160 words per passage, result limit ten and at most two passages per document. The legacy implementation is unchanged. NLI uses the pinned DeBERTa model/revision and 0.9 threshold in benchmarks/connection_run.json. The parser is spaCy 3.8.7 with en_core_web_sm 3.8.0.

| Checker | Assessment unit | Extra requirements |
|---|---|---|
| Legacy | Retrieved passage | Existing name/lexical relevance filter |
| Sentence | Up to eight dependency-event-bearing sentences per passage | Same existing relevance filter |
| Events | Same candidate sentence budget/order | Participant/action/context match; explicit opposition for refutation |

The sentence ablation also depends on dependency-event extraction; it is not an unrestricted sentence splitter baseline. All variants keep the same upstream relevance heuristic. Query and explicit claim are permitted user inputs; gold decisions, reference spans and split labels are evaluation-only. The index is built before question files are opened.

Development groups: Artemis I, retrieval papers, Python documentation. Held-out groups: Starliner, sentence-embedding papers, SQLite documentation. Each split has 18 cases: nine supported, three refuted and six insufficient-evidence cases. All 18 documents remain searchable together. Research papers share background references; this is document-group separation, not strict topic isolation. Held-out outcomes are now observed and must not be reused as fresh validation after further tuning.

See [source manifest](../../data/events/manifest.json), [protocol](../../benchmarks/events/run.json), [questions](../../benchmarks/events/questions.jsonl) and [complete metrics](evaluation/metrics.json).

## New held-out results: 18 cases

| Metric | Legacy | Sentence | Events |
|---|---:|---:|---:|
| Correct overall decisions | 7/18 | 6/18 | 7/18 |
| Correct decisions on 12 supported/refuted cases | 2/12 | 3/12 | 1/12 |
| Incorrect assertions | 7 | 10 | 0 |
| Supported/refuted cases declined | 4/12 | 2/12 | 11/12 |
| Unsupported cases correctly declined | 5/6 | 3/6 | 6/6 |
| Accepted cross-document relationships | 12 | 31 | 0 |
| Reference document pairs recovered with expected relation | 1/4 | 0/4 | 0/4 |

Incorrect assertions include wrong support/refutation or conflict; declines are reported separately. Events' one accepted statement is the Starliner astronauts' launch (starliner-1). Its apparent decision precision is 1/1 and is not evidence of reliable generalization. Connection precision is undefined because it accepts zero public connections.

The six document groups are small and the unsupported examples often use invented prices, quantities or patent-sale claims. Successful abstention here does not establish robust rejection of difficult unsupported real questions.

Development outcomes show the same problem: correct decisions are 8/18 legacy, 9/18 sentence and 6/18 events. Events declines all 12 supported/refuted development cases. Across all 36 public cases, it correctly assesses only one of 24 supported/refuted statements while declining all 12 unsupported statements.

## Retrieval versus verification

All checkers return exactly the same passage IDs and order. On the held-out cases with reference evidence, reference-document recall is 100% at both five and ten results. All required reference documents are present for all four multi-document cases. This is a small 18-document collection, not proof of performance at corpus scale.

Strict marked-span recall is only 58.3% at five and ten results (macro-average over evidence-bearing cases). A document being present does not mean the precise supporting sentence is present. Held-out news has 100% marked-span recall, technical documents 75%, and research papers 0%. Reference spans are not exhaustive: another passage can express the same fact, and a span split at a passage boundary fails this strict containment metric.

Saved [rejection diagnostics](evaluation/event_rejection_diagnostics.json) identify concrete parser failures. In the Orion example, the source actor is extracted as a spacecraft headed by the word spacecraft, while the claim actor is Orion; strict role matching rejects the true match. Research descriptions using we are left unresolved, and Python/CPython naming plus version syntax cause further mismatches. These failures were inspected after the frozen run and were not patched against held-out outcomes.

Thus both passage selection and verification need work. Making the participant filter stricter cannot recover evidence that was not selected. Conversely, full reference evidence is retrieved for the news cases and most still receive abstentions.

Reference-pair recovery measures matching document IDs and the expected relation. An unlisted pair is not automatically false; the reference labels are non-exhaustive. The JSON explicitly names its pair-match rate NOT_precision. Only reviewed pair judgments can support a semantic precision claim.

## Reused regression cases and known misleading links

| Metric over 50 old cases | Legacy | Sentence | Events |
|---|---:|---:|---:|
| Correct decisions | 40/50 | 31/50 | 39/50 |
| Incorrect assertions | 9 | 17 | 0 |
| Answerable cases declined | 1/24 | 2/24 | 11/24 |
| Reference pairs recovered | 19/24 | 9/24 | 7/24 |

These cases influenced development and include authored fictional stories and short source-derived notes. Their scores are regression checks, not independent evidence that the system generalizes.

Reusing the prior assistant review of 25 accepted relationships:

| Checker | Previously useful relations retained (of 17) | Previously misleading relations retained (of 8) |
|---|---:|---:|
| Legacy | 17 | 8 |
| Sentence | 8 | 4 |
| Events | 4 | 0 |

The guard fixes examples such as an executive's resignation versus employees threatening to resign, and a company purchase versus an unsupported patent-sale claim. It also loses useful paraphrases, causal alternations, version-dependent claims and numeric refutations. Eliminating every accepted relation would also eliminate every false one; the retained-useful column is essential.

See [all 25 comparisons](evaluation/PRIOR_REVIEW_REGRESSION.md) and [machine-readable details](evaluation/prior_25_review_regression.json).

## New candidate inspection and independent review

The assistant inspected 25 returned candidates sampled by domain from legacy/events output, including accepted and uncertain pairs. Nine sampled relationships were model-accepted, all by legacy: one is supported by the cited text and eight are misleading. Seven displayed pairs can support their supplied statement, sometimes requiring explicitly noted article context; the event checker accepts none.

Errors often confuse different BERT-based systems or treat an unrelated passage as refutation. These are participant/topic/scope mistakes, not proven literal entity-ID merges. The sample repeats some questions/document pairs and is not a population precision estimate.

Read [the assistant review](ASSISTANT_REVIEW.md) only after completing a blind review if independence is desired. The [blind connection packet](evaluation/review/CONNECTIONS.md), [question pages](evaluation/review/questions.html) and [blank CSV](evaluation/review/judgments.csv) contain 36 question reviews, 25 returned-candidate reviews and five missed-reference-pair reviews. Checker names and proposed labels are withheld from the review pages. Mapping and assistant labels remain separate.

The importer rejects duplicate/missing IDs, invalid decisions and incomplete judgments. Blank rows remain pending, never counted as errors. Reviewer identity is self-reported. See [review instructions](../../docs/EVENT_CHECKER.md#complete-independent-review).

## Time and cost

On the GitHub Actions CPU runner, the public BM25 index took 0.135 seconds; parser loading took 1.35 seconds and NLI loading 8.40 seconds. Download time and explorer/graph construction are excluded from these query numbers.

For six fixed development queries, with models already loaded but NLI, parser and wrapper caches cleared before each query:

| Checker | Mean query time | Median | Range |
|---|---:|---:|---:|
| Legacy | 0.346 s | 0.224 s | 0.143–0.883 s |
| Sentence | 0.611 s | 0.471 s | 0.272–1.440 s |
| Events | 0.270 s | 0.263 s | 0.233–0.339 s |

The event checker sent zero sentences to NLI in these six timing cases because its guards rejected them. Its apparent speed is largely a consequence of abstention. These are six single-run samples, not production latency estimates. The main evaluation's per-case times share caches and must not be compared as standalone latency.

There were 1,192 NLI pair evaluations including timing repeats, totaling 56.52 model seconds. The JSON field name total_unique_nli_pairs_including_timing counts repeated work after cache clears; it is not a globally unique pair count. Paid model API calls and API charges were zero. GitHub Actions compute cost was not measured and is not claimed to be zero.

## Validation and limits

The model-enabled run passed 51 tests, the existing index/query/JSON/HTML/HTTP smoke test, and the new event CLI smoke check. Additional review-import and metric tests pass in subsequent CI. [Validation](evaluation/VALIDATION.json) checks 258 saved query/checker outputs, 3,467 citation slices/hashes, all 40 marked evidence spans across 36 cases, 86 identical retrieval comparisons, corpus fingerprints and metric recomputation. It verifies arithmetic and provenance, not semantic correctness of labels.

All source text snapshots and license notices are committed. HTML extraction removes navigation and images; PDFs retain all pages and normalize line-end hyphenation. Offsets refer to extracted Unicode text, not raw HTML or PDF bytes. The sources are English, selected rather than randomly sampled, and include one publisher for all news. There is no genuine conflicting-accounts case in the new collection; conflict behavior is covered by authored regressions only. Pretrained-model contamination is unknown.

The next useful experiment is to improve passage evidence selection and participant normalization on development data, collect independently judged examples of both useful and misleading links, then freeze a new untouched test set. Do not promote the event guard solely because it eliminates known false positives.
