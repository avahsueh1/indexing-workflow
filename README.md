# Indexing workflow

A runnable experiment for finding and explaining connections across document collections. It compares keyword search, a vector baseline, hybrid search, and graph expansion using identical passages and result limits. It includes full **MultiHop-RAG (609 articles, 2,556 queries)** and **SciFact (5,183 abstracts, 300 test queries)** experiments, plus a small 25-question development example.

**New: [try the connection explorer](docs/CONNECTION_DEMO.md)** to search a collection, inspect cited document pairs, and optionally check a specific statement with a local model. Read the [diversity and claim-checking results](reports/connections/RESULTS.md) and [25-case review](reports/connections/CONNECTION_REVIEW.md); false connections remain a material limitation.

Start with the [pretrained experiment findings](reports/neural/RESULTS.md), [neural workflow and commands](docs/NEURAL_WORKFLOW.md), [original benchmark findings](reports/benchmarks/RESULTS.md), [Graphify source review](docs/GRAPHIFY_REVIEW.md), and [architecture](docs/ARCHITECTURE.md).

## Email, media and agent memory harness

The [email harness](docs/MAIL_HARNESS.md) imports EML, mbox and JSON mail, preserves explicit threads and attachments, handles stable pseudonyms without merging generic redactions, and extracts image text, video frames and timestamped speech. An existing agent can use eight bounded MCP tools and [research instructions](agents/email_researcher.md) to search, inspect sources and save cited notes.

Persistent parsed-mail/media caches, indexed search, bounded context, query caching and compact references for previously delivered excerpts reduce repeated work. Notes are marked unverified and become stale when the collection changes. The harness does not automatically run an answering LLM. Read the [controlled test results and token measurements](reports/mail_harness/RESULTS.md) before relying on it for real deidentified mail.

## Answering agent evaluation

An opt-in [evidence-requirement check](docs/EVIDENCE_REQUIREMENTS.md) adds bounded searches for an explicitly requested project, source type and clip time. In a [synthetic structural diagnostic](reports/evidence_requirements/RESULTS.md), complete evidence retrieval rose from 12/24 to 24/24 answerable cases with larger context packets. This used authored extraction stubs and no LLM calls; it is not an answer-accuracy or token-saving result. [Current project context and data boundary](docs/PROJECT_CONTEXT.md).

The [new memory coverage comparison](reports/memory_coverage/RESULTS.md) tests 20 new questions plus one known regression on 82 generated emails. Memory now always searches sources and sends compact review metadata, but remains experimental: revised memory uses **22.2% more answering tokens than retrieval**, with 14/20 versus 15/20 automatic passes on new questions. The old picture/speech regression is fixed, while a paraphrase still fails. Retrieval remains the default; [per-answer review](reports/memory_coverage/ANSWER_REVIEW.json) documents incorrect dates, partial answers and wrong video timestamps.

Candidate memory now has a separate [review workflow](docs/MEMORY_REVIEW.md). Notes remain pending until an operator reopens their evidence and records approval or rejection; ordinary retrieval exposes only approved current notes. Review remains fallible and does not replace citations. The [larger-model results](reports/stronger_agent/RESULTS.md) and [protocol](docs/STRONGER_AGENT_EVALUATION.md) preserve the earlier unreviewed-memory condition separately. On 12 generated-data questions, Qwen3-8B retrieval used 91.9% fewer answering-model tokens than full context. Unreviewed memory used 18.0% fewer than retrieval, but still asserted an unsupported latest plan despite labeling its answer uncertain; automatic pass rates are not semantic accuracy. The [real Lindo pilot](docs/LINDO_PILOT.md) is prepared but awaiting an approved sample.

A [bounded answering agent](docs/AGENT_EVALUATION.md) now connects a local language model to the email harness. It can request follow-up evidence, answer with source citations, and reuse notes after reopening their sources. The [model evaluation](reports/agent_eval/RESULTS.md) compares full-context answers, retrieval and warm memory, with backend-reported tokens for every model call. In the earlier Qwen3-1.7B experiment, retrieval used 91.8% fewer model tokens than full context. Warm memory saved another 21.1%, but failed all four unsupported questions. The small model also invented facts with valid-looking citations; these results do not establish reliable unattended answering. These are authored development cases, not validation on real deidentified mail.

The opt-in [Lindo delivery profile](docs/LINDO_COMPATIBILITY.md) follows the reviewed section 5 requirements: scoped synthetic contact names/addresses, explicit date interpretation, and delivered transcripts with cue timestamps. Try the generated [Lindo-style example](data/lindo_demo); an actual export is still needed to validate compatibility and answer quality.

## Event-aware checker experiment

An optional [event checker](docs/EVENT_CHECKER.md) extracts participants, actions, targets and dates and checks exact source sentences. The [new full-document evaluation](reports/events/RESULTS.md) covers 18 public documents and 36 provisional questions, plus the 50 prior regression cases. It removes all eight previously reviewed misleading links but retains only four of 17 useful ones. On the new held-out cases it accepts only one of 12 supported/refuted statements, so it remains experimental. Independent human review is pending; the [review packet](reports/events/evaluation/review/CONNECTIONS.md) and blank judgments are ready.

## What is included

- 15 short source-derived notes across NASA reporting, retrieval research papers, and technical documentation; every note links its primary source.
- 10 clearly labeled fictional fixtures for aliases, ambiguous names, similar identifiers, contradictions, and evidence spread across documents.
- BM25, latent semantic indexing (LSI), reciprocal rank fusion, and bounded graph traversal.
- A mention graph with exact source spans and explicit acronym resolution.
- 25 development questions, gold evidence groups, 13 audited entity pairs, and saved per-question predictions.
- Reusable file/JSONL ingestion, saved indexes, evidence queries, and story evidence bundles.
- Tests and GitHub Actions checks.
- Pinned public benchmark downloads, all-query rankings, top-5/top-10 evidence-document coverage, timing/cost reports, and a review of 25 returned graph paths.

**This is a prototype inspired by Graphify, not a benchmark of Graphify itself.** The original CLI defaults to corpus-trained TF-IDF + SVD. A separate experiment adds pinned BGE embeddings, a MiniLM cross-encoder, packed passages, conservative entity matching and evidence-backed event candidates. Both workflows run locally after setup without paid model APIs. The neural setup downloads public model weights.

## Connection demo and diversity experiment

The [new experiment](reports/connections/RESULTS.md) compares document caps on all three corpora and adds 50 explicit-statement cases over 66 example documents. For news BM25, a cap of two increases evidence-document recall@10 from **79.2% to 82.4%**, and all-required-document coverage from **54.1% to 59.6%**. SciFact gets no coverage gain at that cap; NFCorpus gets very little.

The optional statement model gets **17/20** held-out decisions correct, but an assistant review finds **8 misleading links among 25 proposed connections**. Keep its assessments under review. The fresh cases were authored by the assistant and are not an independent real-world benchmark. The demo defaults to search-only mode; it does not generate answers.

Follow [CONNECTION_DEMO.md](docs/CONNECTION_DEMO.md) to index a folder or JSONL file, start the local browser view, enable optional model checks, and save cited HTML/JSON results. [Validation](reports/connections/VALIDATION.json) recalculates the recorded metrics without loading the neural models.

## Pretrained experiment

Measured results favor **packed BM25 for news** and **pretrained hybrid retrieval for scientific collections** as practical starting points. Graph expansion did not deliver consistent gains; keep it as an optional exploration tool. The neural query CLI defaults to hybrid, and all methods remain selectable. The unsupported-question heuristic is still unreliable.

The new experiment compares seven methods under two passage policies on all MultiHop-RAG and SciFact documents/queries, plus **NFCorpus (3,633 documents, 323 test queries)**. It separates the effects of passage construction, neural retrieval, relevance reranking and graph expansion. Read [the measured comparison](reports/neural/RESULTS.md), [all 42 configurations](reports/neural/ALL_METRICS.md), and [the 25-case connection review](reports/neural/CONNECTION_REVIEW.md) before choosing a method.

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[neural]' 'transformers<5'
python -m indexing_workflow.neural_benchmark index path/to/documents --output artifacts/my-neural-index --mode packed
python -m indexing_workflow.neural_benchmark query artifacts/my-neural-index "Your question" --method bm25
python -m indexing_workflow.neural_benchmark query artifacts/my-neural-index "Your question" --method hybrid
python -m indexing_workflow.neural_benchmark stories artifacts/my-neural-index --limit 10
```

See [NEURAL_WORKFLOW.md](docs/NEURAL_WORKFLOW.md) for all six benchmark commands, the frozen protocol, model revisions, graph semantics and timing limits. Event links retain source evidence but do not assert that two passages describe the same event. That earlier workflow has no generated-answer or factual-support classifier. The separate [connection demo](docs/CONNECTION_DEMO.md) now adds optional explicit-statement NLI assessment; it still does not generate answers or establish factual truth.

## Run it

Use Python 3.10 or newer. Run these commands from the repository root:

```sh
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```sh
source .venv/bin/activate
```

Install and evaluate:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
python -m indexing_workflow evaluate --out reports/reproduced
```

Open `reports/reproduced/RESULTS.md`. The folder also contains `metrics.json`, `per_question.csv`, `predictions.jsonl`, `graph.json`, and `story_bundles.json`. No network access is needed after installing NumPy.

## Run the full public benchmarks

```sh
python -m indexing_workflow.benchmarks download --dataset both
python -m indexing_workflow.benchmarks run --dataset both
python benchmarks/package_results.py
python -m benchmarks.validate_results
```

See [the protocol](benchmarks/README.md) for downloads, source provenance, separate gold files, metric definitions and limitations. Raw articles and saved indexes stay outside Git. Compressed prediction traces are committed with the reports.

At top ten **passages**, the fraction of labeled documents retrieved was:

| Method | MultiHop-RAG | SciFact |
|---|---:|---:|
| BM25 | **73.3%** | **74.4%** |
| Semantic (64-dimensional LSI) | 24.2% | 29.5% |
| Hybrid | 63.9% | 65.5% |
| Graph-assisted | 58.5% | 55.9% |

BM25 was strongest in these original LSI runs. Graph expansion regressed against hybrid on both corpora. Document coverage does not prove passage support, and the abstention heuristic is unreliable. LSI is corpus-trained word-pattern retrieval. These older scores remain unchanged; pretrained models are evaluated separately in the new report.

## Ask a question

```sh
python -m indexing_workflow index --out artifacts/index
python -m indexing_workflow query "Which recall might relate to P-17?" --index artifacts/index
python -m indexing_workflow query "Which recall might relate to P-17?" --index artifacts/index --method graph
python -m indexing_workflow stories --index artifacts/index
```

The original CLI retains its hybrid default; use `--method bm25` for the strongest baseline in the original LSI experiments. Select `bm25`, `semantic`, `hybrid`, or `graph` to compare. On the development corpus, use `--corpus news`, `research`, `technical`, or `synthetic` to restrict retrieval.

The response returns evidence candidates and source locations. `candidate_evidence` does **not** mean a question has been answered correctly. `insufficient_evidence` is a weak heuristic, not a reliable factual verifier. A graph connection means shared entity mentions; it does not prove causation, agreement, or identical events.

## Small development example

At top five passages, on the 20 answerable development questions:

| Method | Recall@5 | All required evidence groups retrieved |
|---|---:|---:|
| BM25 | 0.671 | 0.700 |
| LSI | 0.833 | 0.700 |
| Hybrid | 0.787 | 0.800 |
| Graph expansion | 0.662 | 0.600 |

Graph expansion is not an automatic improvement. The full report retains wins, regressions, false links, and failures to abstain. Citation integrity is a mechanical text/offset check, not an entailment score. This dataset is small, authored alongside the code, and contains summaries and synthetic cases; results do not establish production quality or generalization to full documents.

## Bring another corpus

```sh
python -m indexing_workflow index --input path/to/documents --out artifacts/my-index
python -m indexing_workflow query "Your question" --index artifacts/my-index
```

Folders support `.txt`, `.md`, `.html`, and `.htm`. Subfolder names become corpus namespaces. Alternatively supply a UTF-8 JSONL file following [the data format](data/README.md). Keep a shared corpus namespace for documents whose entities should be linked. Convert PDF/Office/audio inputs with an appropriate external parser first and preserve source metadata.

For larger collections, add `--semantic sparse_lsi` to `index`; the original `lsi` option keeps a small dense-matrix limit. Large saved indexes omit explicit passage-pair enumeration while retaining mentions and entity adjacency for traversal.

For the original small development example with its optional neural backend:

```sh
python -m pip install -e ".[neural]"
python -m indexing_workflow evaluate --semantic neural --model sentence-transformers/all-MiniLM-L6-v2 --out reports/neural-demo
```

This requires downloading model weights or supplying a local model directory. Pass `--revision` with a model commit for reproducibility. The command fails explicitly if the backend is unavailable; it does not silently substitute LSI.

## How to continue the research

1. Read the measured failures and inspect ranking IDs in the benchmark `predictions.jsonl.gz` files against the saved passage index.
2. Define separate development and final evaluation partitions, grouped by related stories/documents, before further tuning. The two full-corpus runs are now the recorded baseline.
3. Use the pretrained ablations to select a retrieval baseline; retain graph expansion only where its measured gains justify it.
4. Evaluate a semantic extractor and further entity resolution changes on a separate development split, then a fresh corpus.
5. Add independent citation-entailment judgments and a calibrated answerability model. The current lexical gate remains a diagnostic heuristic.

The [Graphify review](docs/GRAPHIFY_REVIEW.md) identifies the upstream code studied and the integration points. The [architecture](docs/ARCHITECTURE.md) distinguishes implemented behavior from the scaling and extraction work still needed.

