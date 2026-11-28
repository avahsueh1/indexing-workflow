# External benchmark reproduction

This page documents the original LSI baseline. The later BGE/MiniLM, passage-packing and event-graph comparisons are documented in [NEURAL_WORKFLOW.md](../docs/NEURAL_WORKFLOW.md), with their frozen settings in [neural_run.json](neural_run.json).

This experiment indexes **all 609 MultiHop-RAG articles** and **all 5,183 SciFact abstracts**. It evaluates **all 2,556 MultiHop-RAG queries** and **300 SciFact queries selected by BEIR test qrels**. The configuration in [protocol.json](protocol.json) was fixed before scoring either dataset; no hyperparameters or abstention thresholds were selected from the results. The questions were authored externally, but this is one experiment, not proof of generalization to every corpus.

## Run

From the repository root, with Python 3.10+ and the project's NumPy dependency installed:

```sh
python -m indexing_workflow.benchmarks download --dataset both
python -m indexing_workflow.benchmarks run --dataset both
python benchmarks/package_results.py
python -m benchmarks.validate_results
```

Use `--dataset multihop` or `--dataset scifact` for one collection. Use `--out reports/reproduced-benchmarks --artifacts artifacts/reproduced-benchmarks` to preserve the checked-in reports. The packaging helper targets the default report directory and is only necessary before committing fresh predictions.

Downloads use pinned files and fail on SHA-256 mismatches. [sources.json](sources.json) records versions, provenance and licenses. The news corpus and updated questions match the official release's LFS hashes. SciFact uses a pinned GitHub mirror of the BEIR files, checked for integrity, counts and referenced IDs; its bytes have not been independently compared with the original ZIP. Raw corpora, source text and saved indexes are ignored by Git. Do not substitute the earlier MultiHop question release: its hash differs.

## Index and label separation

`load_corpus` reads only the source corpus. It includes article title, author, publisher, category and publication date as document text because some queries ask about metadata. Scientific abstracts include their titles. The index is built and saved **before** the evaluation questions are loaded. Gold answers and annotated facts are never put into searchable text. The index directory contains documents, vectors, index metadata and a mention graph; the evaluation question file is stored outside it.

No questions are used for SVD fitting, alias extraction, thresholds, candidate selection or ranking. Every corpus document remains searchable, including documents unrelated to a given question. The four methods share the same passages, segmentation, query text and result limits.

## What the scores mean

- **Gold-document recall@k:** fraction of labeled relevant documents represented among the first k **passages**. Retrieving three passages from one article still covers only one article.
- **All gold documents@k:** fraction of answerable questions for which every labeled document is represented. For MultiHop-RAG this measures cross-document coverage. SciFact relevance judgments do not necessarily mean every relevant paper is logically necessary to answer a claim.
- **Novel-document nDCG@k:** rewards the first appearance of each relevant document at its original passage rank. This is explicitly not official BEIR document-ranked nDCG.
- **Abstention recall:** fraction of labeled unanswerable queries flagged as insufficient evidence. **False abstention:** fraction of answerable queries rejected. SciFact test qrels do not provide null questions, so its abstention recall is unavailable.
- **Citation integrity:** exact text, offsets and source-location consistency. It does not establish that a passage entails a claim.

These primary scores measure evidence-document retrieval, not full answer correctness or semantic support of each returned passage. A relevant article can contain irrelevant passages. The graph audit reviews this distinction on a small sample. There is no generated-answer evaluation or claim-support classifier in this experiment.

Retrieval metrics score the candidate lists even when the gate flags insufficient evidence; gate outcomes are reported separately.

## Methods and timing

BM25 uses inverted postings with the original scoring formula. Semantic search uses **64-dimensional corpus-trained latent semantic indexing**, with sparse TF-IDF and seeded randomized SVD (42; two power iterations; 16 oversamples). It requires only NumPy and is not a pretrained language model. The implementation avoids a dense passages-by-vocabulary matrix and is checked against exact SVD on a full-rank test. See the [randomized SVD reference](https://scikit-learn.org/stable/modules/generated/sklearn.utils.extmath.randomized_svd.html).

Hybrid fuses the first 30 BM25 and semantic candidates using reciprocal rank fusion (constant 60). Graph search expands the first three hybrid seeds one hop through shared entity mentions, downweights high-degree entities, and fuses up to 30 expanded candidates with hybrid. Surface-form matching and explicit acronym resolution do not guarantee entity identity, agreement, causation or a shared event.

The unchanged abstention gate requires lexical evidence and at least 25% query-term coverage in the first three results. It is a weak retrieval heuristic. No tuning is performed to improve its null-query score.

Queries get one unscored warmup per method; execution order rotates across queries. Top five is the prefix of the same top-ten call, so timing is shared between cutoffs. Timings include the BM25-based gate even for semantic search. Index stage times separate chunking, keyword indexing, semantic fitting and graph construction; serialization is reported separately. Cost reports exclude hardware, electricity, data transfer and review/development labor.

## Review and uncertainty

From actual returned graph paths, the runner selects 15 news connections and 10 scientific connections by a stable hash of dataset, origin passage, target passage and entity. The selection does not depend on success or gold labels. The saved local candidates include complete passage context; [connection_review.json](connection_review.json) records the assistant's individual judgments. This is an assistant review, not independent human or scientific adjudication, and the small returned-path sample does not estimate precision over all possible graph edges.

Paired bootstrap intervals compare graph with hybrid on the same queries (2,000 samples, seed 42). They resample queries, not events or document clusters; related questions limit their interpretation. All results, including regressions and abstention failures, are retained.

## Inspect saved results

The report folder contains human-readable results, aggregate metrics with category breakdowns, per-query CSVs, and compressed prediction traces. To inspect a trace:

```python
import gzip, json
with gzip.open("reports/benchmarks/multihop/predictions.jsonl.gz", "rt", encoding="utf-8") as f:
    prediction = json.loads(next(f))
print(prediction)
```

To query a saved full-corpus index after reproduction:

```sh
python -m indexing_workflow query "Which articles describe the same launch?" --index artifacts/benchmarks/multihop/index --method graph --top-k 10
```

## HotpotQA scope

HotpotQA was not run. Its [distractor setting](https://hotpotqa.github.io/) supplies ten paragraphs per question; its fullwiki setting requires retrieval from the processed Wikipedia corpus. Pooling a sample of distractor contexts would be a custom subset, not the official fullwiki benchmark. Any future run must name the setting and corpus size.
