# Full-corpus benchmark findings

**BM25 is the strongest tested retrieval method on both collections. The current graph expansion reduces average retrieval quality, and the abstention heuristic is unreliable.** This is evidence about this implementation with corpus-trained LSI, not a conclusion that pretrained semantic search or graph retrieval cannot work.

The experiment indexes all **609 MultiHop-RAG articles** and **5,183 SciFact abstracts**, then evaluates all **2,556 news queries** and **300 SciFact test queries**. The news set includes 2,255 answerable and 301 unanswerable queries. SciFact's BEIR test qrels provide no unanswerable-query evaluation. Answers, questions and relevance labels are outside the index. Source versions and checksums are pinned in [sources.json](../../benchmarks/sources.json).

## Retrieval

Each result is a passage of at most 160 words. **Recall** measures the fraction of gold documents represented among the first k passages. **All gold** measures how often every labeled document is represented. Duplicates from one document receive no extra credit. These are document-coverage proxies, not a check that each passage actually supports an answer. Retrieval metrics score candidate lists independently of the abstention decision.

| Dataset | Method | Recall@5 | Recall@10 | All gold@5 | All gold@10 |
|---|---|---:|---:|---:|---:|
| MultiHop-RAG | BM25 | 60.9% | **73.3%** | 30.7% | **45.9%** |
| MultiHop-RAG | Semantic: LSI | 16.2% | 24.2% | 2.6% | 5.7% |
| MultiHop-RAG | Hybrid | 45.2% | 63.9% | 14.1% | 33.8% |
| MultiHop-RAG | Graph-assisted | 38.0% | 58.5% | 9.1% | 26.8% |
| SciFact | BM25 | 68.6% | **74.4%** | 67.0% | **72.7%** |
| SciFact | Semantic: LSI | 19.7% | 29.5% | 18.3% | 28.3% |
| SciFact | Hybrid | 51.5% | 65.5% | 49.7% | 64.3% |
| SciFact | Graph-assisted | 38.8% | 55.9% | 37.0% | 54.0% |

For news, graph expansion changes recall@10 by **-5.4 percentage points** versus hybrid. It helps 345 answerable queries, leaves 1,308 unchanged, and hurts 602. On SciFact the difference is **-9.6 points**, with 14 improvements, 240 ties and 46 regressions. The direction of the average result carries over to the scientific corpus. Query-level bootstrap intervals are included in each full report, but related queries are not independent events.

The semantic arm is sparse TF-IDF plus **64-dimensional randomized SVD**, fitted only on each corpus. It is not a pretrained embedding model. Fusion with this weak semantic arm lowers the stronger keyword baseline. A modern neural encoder was not available in the execution environment and has not been evaluated here.

## Unsupported questions

| Method | News null queries correctly declined | Answerable news queries wrongly declined | Answerable SciFact queries wrongly declined |
|---|---:|---:|---:|
| BM25 | 21.3% | 8.3% | 0.3% |
| LSI | 94.0% | 79.2% | 26.7% |
| Hybrid | 47.8% | 19.8% | 1.3% |
| Graph-assisted | 75.1% | 38.6% | 5.0% |

The high LSI null-query detection rate comes with rejection of most answerable news queries. It is not evidence of a good factual verifier. Even BM25 accepts **237 of 301** unsupported questions and wrongly declines **188 of 2,255** answerable questions. The unchanged gate only checks lexical presence and 25% query-token coverage in the first three passages. No generated answers were produced or evaluated.

## Review of proposed connections

The [individual review](CONNECTION_REVIEW.md) covers 25 directed returned graph paths: 15 news and 10 scientific paths, representing 24 distinct undirected passage pairs. The sample was selected by a fixed hash rule without filtering for success. This is an assistant close reading, not independent human validation.

- **4 useful targets, 4 partially useful, 17 unsupported for the specific question.** A useful target need not answer every part of a question. These judgments are not an overall graph-precision estimate.
- A football table heading, `Date Kickoff (ET)`, became a false global acronym definition. Later `ET` time-zone mentions were consequently labeled `Date Kickoff`.
- `CONCLUSIONS` was treated as an entity; `OH` was extracted from the longer chemical notation `25(OH)D`; `On Wall Street` included a preposition in the entity span. The OH-linked pair appears in both directions in the sample.
- Generic roles, concepts and statistics such as `CEO`, `IPO`, `DNA` and `AOR` connected passages without establishing a shared person, event or scientific claim.
- Correct names also led to irrelevant evidence: a shared football club linked different matches; a shared stem-cell type linked a different gene from the one in the query.
- A useful example linked the Hipgnosis/HSF valuation issue with the chair transition, both facts asked for by the query.

All 114,240 returned passage citations passed mechanical text/offset/source checks. This confirms traceability, not answer support. The review demonstrates why those measures must remain distinct.

## Time and cost

| Dataset | Index construction, all components | Save index | Saved index size | Median BM25 query | Median LSI query | Median hybrid query | Median graph query |
|---|---:|---:|---:|---:|---:|---:|---:|
| MultiHop-RAG | 8.235 s | 2.219 s | 74.52 MiB | 15.74 ms | 60.17 ms | 60.41 ms | 61.17 ms |
| SciFact | 5.947 s | 1.545 s | 61.39 MiB | 2.25 ms | 7.47 ms | 7.33 ms | 8.86 ms |

These are one warm-process query pass, with rotating method order and identical top-ten calls. Top-five scores use the prefix of those calls. Semantic search also runs BM25 for the existing gate. Index stage timings and p95 query times are in the dataset reports. The benchmark execution made **zero paid API calls ($0 API charges)**; hardware, electricity, transfer, assistant interaction, development and review labor are excluded.

## What to change next

1. **Keep BM25 as the baseline to beat.** Use `--method bm25` for the strongest method measured here. These results do not justify adding the current graph expansion to production.
2. **Evaluate a pretrained encoder and a reranker.** Repeat the same frozen evidence coverage tests before drawing conclusions about neural semantic retrieval. The current LSI result does not test it.
3. **Improve passage formation.** The existing paragraph-preserving splitter produces 29,024 news passages, with a median of only 29 words; 11,125 contain fewer than 20 words. Test packing adjacent short paragraphs while preserving exact offsets. Fragmentation is a plausible contributor to poor context, not a causal finding established by this run.
4. **Validate entity types and aliases.** Filter headings, generic statistics and job titles from identity links; retain full biomedical identifiers; require contextual evidence before propagating acronym expansions. Then test whether expansions add facts relevant to the query.
5. **Replace the abstention gate with evidence-support checks.** Evaluate null detection together with false rejection, and audit actual passage entailment. Do not equate a shared word or relevant article with sufficient evidence.

Do not tune these changes against the same scored queries and then call the results an untouched test. Define separate development and final evaluation partitions, preferably grouped by related stories/documents, before the next iteration.

## Reproduce and inspect

- [Commands, evaluation definitions and limitations](../../benchmarks/README.md)
- [News results](multihop/RESULTS.md) and [scientific results](scifact/RESULTS.md)
- [Review judgments and evidence locations](../../benchmarks/connection_review.json)
- Each dataset folder includes aggregate metrics, category breakdowns, per-query CSVs and `predictions.jsonl.gz` with every returned ranking and graph proof path.

MultiHop-RAG source bytes match the official release hashes. SciFact is a pinned BEIR-format mirror, validated for checksums, counts and references but not independently byte-compared with the original BEIR ZIP. No raw source articles are committed. HotpotQA was not run; its ten-paragraph distractor setting and full-Wikipedia retrieval setting are explicitly distinguished in the reproduction notes.
