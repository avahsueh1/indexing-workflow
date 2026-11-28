# Document diversity and connection demo

**Two passages per document is a useful default for exploring news connections, while model-based relationship labels still need review.** On all 609 MultiHop-RAG articles, BM25 evidence-document recall@10 rises from 79.18% to 82.37%; all required documents appear for 59.60% of answerable queries, versus 54.10% without the cap. That is 124 additional fully covered queries out of 2,255. The separate statement diagnostic gets 17/20 held-out decisions correct, but the 25-link assistant review finds eight misleading links.

The statement set is not independently authored or human-annotated; the assistant authored its cases and code. Use the [demo guide](../../docs/CONNECTION_DEMO.md) to try your own documents. BM25 and a cap of two remain the frozen demo defaults; optional BGE hybrid search and NLI checking are explicit switches.

## Protocol and provenance

Source/settings freeze: [695b5d0](https://github.com/avahsueh1/indexing-workflow/commit/695b5d06e0f35737acc2c21c318e8adbd09b0317), before reading model outcomes. [Model experiment run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46190523964). [Protocol](../../benchmarks/connection_run.json). Model code, the 66 documents, 50 labeled cases, thresholds and selection rules were not changed after viewing the results. Later commits add instructions, review, smoke checks and independent metric recalculation. They do not rerun or tune the model.

The diversity experiment uses the same documents, token-aware packed passages (160 words / 400 BGE tokens), result limits and top-100 candidate pool within each method. It compares no document cap, at most two passages, and at most one. BM25 and BGE/BM25 reciprocal-rank fusion are tested on all 2,556 MultiHop-RAG, 300 SciFact and 323 NFCorpus queries. Gold labels are opened only after document-only indexes are saved. The 301 MultiHop-RAG unsupported queries are ranked but excluded from evidence-document coverage averages; diversification does not evaluate their answerability.

This is a new document-cap ablation. The [previous pretrained comparison](../neural/RESULTS.md) still supplies the dense-only, reranking and graph-assisted comparisons. Those scores remain unchanged. Its fusion candidate depth was 30; this run uses 100, so hybrid scores should be compared within this run when estimating the effect of a cap.

SciFact labels evidence abstracts; NFCorpus labels relevant documents, which are not a set that must all be retrieved to answer a question. All-gold coverage for these datasets is descriptive and must not be presented as multi-hop connection success. These are top-k passage metrics with unique document credit, not official document-ranked BEIR metrics. No HotpotQA experiment was run; a ten-paragraph distractor test would not measure full-Wikipedia retrieval.

## Retrieval results

Every table value below is calculated over labeled/answerable queries. Recall counts unique gold documents appearing in the first five or ten passages. A cap can return fewer than ten hits when the candidate pool lacks enough eligible documents; BM25 excludes zero-scoring passages.

| Corpus | Method | Cap per document | Recall@5 | Recall@10 | All gold@10 | Distinct docs@10 |
|---|---|---:|---:|---:|---:|---:|
| MultiHop-RAG | bm25 | none | 66.51% | 79.18% | 54.10% | 6.26 |
| MultiHop-RAG | bm25 | 2 | 69.31% | 82.37% | 59.60% | 7.58 |
| MultiHop-RAG | bm25 | 1 | 73.53% | 86.34% | 67.32% | 10.00 |
| MultiHop-RAG | hybrid | none | 62.87% | 76.27% | 48.29% | 5.83 |
| MultiHop-RAG | hybrid | 2 | 66.34% | 79.97% | 54.86% | 7.38 |
| MultiHop-RAG | hybrid | 1 | 71.28% | 85.30% | 64.21% | 10.00 |
| SciFact | bm25 | none | 68.64% | 74.38% | 72.67% | 8.91 |
| SciFact | bm25 | 2 | 68.64% | 74.38% | 72.67% | 9.00 |
| SciFact | bm25 | 1 | 69.72% | 75.12% | 73.33% | 10.00 |
| SciFact | hybrid | none | 74.31% | 80.11% | 78.33% | 8.61 |
| SciFact | hybrid | 2 | 74.31% | 80.11% | 78.33% | 8.71 |
| SciFact | hybrid | 1 | 75.25% | 81.43% | 79.67% | 10.00 |
| NFCorpus | bm25 | none | 11.11% | 13.14% | 3.72% | 7.11 |
| NFCorpus | bm25 | 2 | 11.12% | 13.16% | 3.72% | 7.15 |
| NFCorpus | bm25 | 1 | 11.53% | 13.87% | 4.02% | 8.05 |
| NFCorpus | hybrid | none | 12.80% | 15.79% | 4.33% | 8.78 |
| NFCorpus | hybrid | 2 | 12.84% | 15.82% | 4.33% | 8.82 |
| NFCorpus | hybrid | 1 | 13.39% | 16.80% | 4.64% | 10.00 |

For news, BM25 remains ahead of hybrid at each cap. At cap two, the all-gold gain is 5.50 percentage points for BM25 and 6.56 points for hybrid. For SciFact, cap two adds no gold-document coverage at either cutoff. For NFCorpus, hybrid recall@10 gains only 0.035 percentage points at cap two. Cap one improves distinct-document coverage more strongly but retains less evidence from each document.

**Document recall is nondecreasing by construction under this cap policy:** it preserves the first occurrence of each document while replacing some repeated passages with later candidates. The zero-loss comparison counts therefore do not prove that the removed passages were dispensable. The experiment measures the size of the document-coverage gain, not an improvement in passage entailment or answer quality. Keep cap two as a practical exploratory tradeoff; do not declare it universally optimal.

Paired recall@10 changes versus no cap, in percentage points (2,000 query-bootstrap resamples):

| Corpus | Method | Cap | Mean change | Descriptive 95% interval | Queries improved |
|---|---|---:|---:|---:|---:|
| MultiHop-RAG | bm25 | 2 | 3.189 | [2.716, 3.681] | 185 |
| MultiHop-RAG | bm25 | 1 | 7.158 | [6.478, 7.790] | 420 |
| MultiHop-RAG | hybrid | 2 | 3.695 | [3.208, 4.213] | 213 |
| MultiHop-RAG | hybrid | 1 | 9.028 | [8.285, 9.760] | 526 |
| SciFact | bm25 | 2 | 0.000 | [0.000, 0.000] | 0 |
| SciFact | bm25 | 1 | 0.733 | [0.000, 1.735] | 3 |
| SciFact | hybrid | 2 | 0.000 | [0.000, 0.000] | 0 |
| SciFact | hybrid | 1 | 1.317 | [0.317, 2.583] | 6 |
| NFCorpus | bm25 | 2 | 0.013 | [0.000, 0.034] | 3 |
| NFCorpus | bm25 | 1 | 0.722 | [0.400, 1.132] | 46 |
| NFCorpus | hybrid | 2 | 0.035 | [0.004, 0.081] | 4 |
| NFCorpus | hybrid | 1 | 1.008 | [0.661, 1.384] | 59 |

Questions about the same stories are dependent, so these intervals are descriptive rather than independent-event confidence guarantees. All three public benchmarks have now been inspected in this project; none is a fresh final evaluation set for later tuning. Model pretraining contamination has not been ruled out.

Full per-corpus tables and machine-readable metrics: [MultiHop-RAG](diversity/multihop/RESULTS.md), [SciFact](diversity/scifact/RESULTS.md), [NFCorpus](diversity/nfcorpus/RESULTS.md). Each folder retains compressed all-query rankings and per-question scores.

## Explicit-statement checking

The fresh set contains 66 documents (60 fictional fixtures and six short NASA-derived notes) and 50 query/statement cases. The frozen default uses two passages per document. Development and held-out partitions each have 20 cases from disjoint fictional story groups; ten public checks use the NASA notes. The assistant authored the data, labels and implementation. Held-out scores were unseen at freeze time, but the author knew the cases. This is not an independent natural-corpus test.

| Split | Correct four-way decisions | Unsupported statements declined | Legacy lexical gate declined | Wrongly declined decisive cases | Accepted connections matching gold pair/relation |
|---|---:|---:|---:|---:|---:|
| Development | 13/20 | 8/11 | 1/11 | 1/9 | 7/12 |
| Held-out | 17/20 | 9/11 | 2/11 | 0/9 | 7/11 |
| NASA notes | 10/10 | 4/4 | 0/4 | 0/6 | 5/5 |

Four-way decisions are supported, refuted, conflicting, or insufficient evidence. A false refutation of an unsupported statement counts as an error even if the final answer would have been negative. The lexical gate supplies only a proceed/decline baseline, not a four-way classifier. NLI results include the named-anchor/lexical eligibility guard; this is not a pure model-only ablation.

All required documents were retrieved for every decisive fresh case at every cap. All three caps produced the same NLI decisions and connection counts. This small set therefore shows no evidence that diversification improved claim assessment. Its repeated paragraphs did not prevent the other gold document from appearing in the top ten. The model confidently assessed all required documents in 7/9 development, 7/9 held-out and 5/6 NASA cases.

Held-out failures remain visible:

- `fiction-elara-main`: the executive's resignation is wrongly placed in conflict with employees threatening to resign. The participants differ.
- `fiction-kestrel-unknown`: a company purchase is treated as refuting an unsupported claim about a later patent sale. Neither passage discusses that sale.
- `fiction-cobalt-unknown`: an unsupported statement is classified as refuted instead of insufficient evidence.

The NASA set's 10/10 statement decisions do not imply perfect connection discovery: only 5/6 expected pairs were accepted. In `public-q07`, both Ingenuity notes contain the flight count, but one passage's entailment score is 0.821, below the frozen 0.9 threshold. No threshold was changed after inspection. These short, related notes are much easier than full articles and share one publisher.

The benchmark checks a specific user-supplied statement. It does not generate answers from questions, evaluate arbitrary-question answerability, or prove real-world truth. Passage-to-passage NLI without a supplied statement is available in the demo and unit tested, but its accuracy was not benchmarked here. Model-free matching also misses some names, including the shared Ingenuity name in the two notes.

## Connection review and examples

The [25-case review](CONNECTION_REVIEW.md) found **17 supported links and 8 misleading links**. This is assistant inspection, not independent human judgment. The sample mixes partitions and includes several pairs for one query. False links primarily confuse participants and event scope; shared-name detection can be correct while the asserted relationship is wrong. The complete accepted set contains 19 correct gold pairs out of 28 emitted links.

Saved HTML and JSON show both successes and failures. Download an HTML file and open it locally; GitHub's source view does not run the demo.

| Example | What it shows |
|---|---|
| [Mira resignation](fresh/fiction-mira-main.html) / [JSON](fresh/fiction-mira-main.json) | Correct agreement plus false conflicts about employees. |
| [Helix field test](fresh/fiction-helix-main.html) / [JSON](fresh/fiction-helix-main.json) | Missed conflict despite retrieving both accounts. |
| [Ingenuity](fresh/public-q07.html) / [JSON](fresh/public-q07.json) | Correct statement decision, missing the expected two-document link. |
| [Unsupported sample claim](fresh/public-q06.html) / [JSON](fresh/public-q06.json) | Declines the supplied statement for lack of retrieved support. |

The explorer displays publication sequences separately and always flags them as distinct from event chronology. It does not claim same-event identity or independent corroboration.

## Time and cost

All models ran on GitHub-hosted Ubuntu CPUs with two Torch/BLAS threads. Index timings below include token-aware packing, BM25 construction and BGE passage embeddings shared by both retrieval methods. They are not standalone BM25-only indexing costs. Model setup and query replay are separate.

| Corpus | Documents / passages | Shared index seconds | Model setup seconds | Evaluation seconds | BM25 median query ms, cap 2 | Hybrid median query ms, cap 2 |
|---|---:|---:|---:|---:|---:|---:|
| MultiHop-RAG | 609 / 8450 | 708.16 | 8.42 | 84.27 | 2.43 | 39.17 |
| SciFact | 5183 / 9477 | 854.91 | 4.71 | 4.76 | 1.37 | 31.70 |
| NFCorpus | 3633 / 7044 | 656.62 | 6.34 | 2.52 | 0.64 | 24.78 |

Query timings replay the first ten questions per configuration without query-vector caching and exclude index/model loading. They are small, ordered samples, not a load test. Full p95 values are in each metrics file. The exhaustive evaluation batches shared query embeddings across caps; its wall time is not standalone query latency.

The fresh 66-document / 87-passage BM25 index took 0.010 seconds. All 150 query/cap variants took 14.80 seconds after model setup, with 136 unique NLI pairs and 14.40 seconds in the cached scoring routine. Model initialization/download time was not measured for this fresh run; the cache means dividing elapsed time by 150 would understate an uncached query's cost. No fresh pairs exceeded the 512-token NLI limit; longer pairs in other corpora are explicitly left unassessed rather than silently truncated.

**Paid model API calls: 0; paid model API cost: $0.** This excludes GitHub/CPU billing, electricity, downloads and labor. A zero API bill is not a zero total operating cost.

## Validation and reproducibility

[Validation output](VALIDATION.json) and the [successful collection/validation run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46191723680) record checks over:

- 19,074 retrieval rankings, 38,148 per-query metric rows and 188,912 retrieved-hit offsets across the three full corpora.
- 150 fresh query variants, 1,316 exact source citations, 180 proposed connections and the 25 reviewed sample memberships.
- Pinned source hashes, corpus sizes, unique query/method/cap coverage, result limits, finite scores, aggregate scores and paired mean/win/tie/loss counts.

Fresh citations are checked against exact source text, character offsets and SHA-256 hashes. Diversity traces preserve source offsets but not quote hashes, so their validation checks bounded, consistent offsets against the pinned documents. The validator does not rerun neural models, independently judge semantic correctness, replay the legacy gate, or resample bootstrap intervals. Those limits are included in its output.

The full suite has 41 passing tests on Python 3.10 and 3.12. The integration check exercises document indexing, saved-index queries, JSON/HTML export, the local browser form, and rejected malformed/origin-mismatched requests. The model experiment and collection jobs also passed tests on Python 3.11. See the [reproduction commands](../../docs/CONNECTION_DEMO.md#reproduce-the-experiments).

## What this enables next

Use the demo to collect real examples of the connections the project needs. Keep source passages and reviewer judgments together. The next extraction work should explicitly match participants, roles, events and dates, then distinguish unknown from contradicted statements. Test those changes on new independently labeled stories; do not keep tuning on this observed set. Entity/claim extraction and sentence-level evidence judgments matter more now than adding more graph edges.
