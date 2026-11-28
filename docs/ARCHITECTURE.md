# Architecture and extension points

## Current executable workflow

1. `data.py` reads UTF-8 JSONL or a folder of TXT, Markdown, and HTML. HTML scripts/styles are removed; other layout cleanup is intentionally basic. Binary PDFs, Office files, audio, and OCR need an external adapter.
2. Paragraph boundaries and exact text offsets produce passages of at most 160 whitespace-separated words. Long paragraphs use fixed-size word windows without overlap. No invented page coordinates are added.
3. `retrieval.py` builds BM25 with inverted postings and a distributional vector baseline. The original dense LSI uses 16 dimensions; the `sparse_lsi` backend uses sparse TF-IDF and 64-dimensional seeded randomized SVD without allocating the full term matrix. The original external benchmarks use the latter. The separate neural experiment below evaluates pinned pretrained models.
4. `graph.py` extracts literal candidate names, acronyms, and identifiers, detects explicit long-name/acronym declarations, and records the exact mention spans. Unique explicit aliases are shared within a corpus. Ambiguous acronym expansions resolve only within a document when possible. Otherwise the mention remains document-scoped.
5. Entity identity is namespaced by `corpus`. Cross-corpus homonyms cannot merge, at the cost of missing genuine cross-domain identity. Generic exact names within a corpus can still merge incorrectly; the audit includes this failure.
6. Hybrid retrieval combines top-30 BM25 and semantic lists with RRF constant 60. The graph experiment starts from the top three hybrid seeds, traverses one shared-entity hop, downweights high-degree entities, filters very broad hubs, and fuses the expansion list with hybrid. All methods return the same top-k budget.
7. Responses contain original passage text, document IDs, offsets, source URLs, scores, and optional graph paths. The evidence gate uses any lexical hit plus 25% query-term coverage across the leading candidates. It is deliberately weak and is measured as such.
8. `evaluation.py` reads questions only after constructing the index. It calculates retrieval, evidence coverage, abstention, citation integrity, latency, and a selected-pair entity audit. It exports exact per-query predictions.
9. `benchmarks.py` verifies pinned source files, indexes full MultiHop-RAG/SciFact corpora, then loads their external labels. It scores unique evidence-document coverage in top-5/top-10 passages and saves rankings, category results, gate errors, cost/timing and a deterministic review sample. The benchmark JSONL traces contain IDs and proof paths; resolve IDs against the saved index to inspect source text.

## Pretrained extension

`neural_workflow.py` adds BGE embeddings, a MiniLM relevance cross-encoder, and seven fixed retrieval variants. `chunking.py` packs adjacent short source spans with word/token caps. `grounded_graph.py` filters generic mention candidates, validates acronym initials, records sentence/action event candidates with exact source offsets, and supports query-focused expansion. Its events preserve negation/uncertainty flags and separate publication dates from literal date mentions. These flags and participant candidates are lexical heuristics, not semantic role or contradiction judgments.

`neural_benchmark.py` evaluates both passage policies on MultiHop-RAG, SciFact and NFCorpus. It constructs and saves each document-only index before loading labels. Reranked methods share the same 20-candidate budget, and all methods return ten passages. The runner shares expensive duplicate pair scores across experiment variants, then measures separate standalone query replays. The original implementation and reports remain available for comparison. See [the neural workflow](NEURAL_WORKFLOW.md) for commands, exact comparisons and limitations.

The neural index saves exact passages and model settings alongside vectors. Fingerprints detect changed document, passage or vector files. The reusable query CLI returns citations and candidate paths; its story command groups event mentions by candidate entity. Neither command emits a verified narrative.

## Saving and loading

`index` writes normalized documents, model state, compressed vector arrays, and an inspectable graph. `query` reloads saved vector state without rerunning SVD. Lexical counts and the deterministic mention graph are reconstructed from saved passages on load. This is suitable for a small prototype; a long-running service should keep its index resident.

An index stores a corpus fingerprint. Altering saved document text without rebuilding causes loading to fail. Adding, modifying, or deleting a source currently requires a complete rebuild; the rebuild removes obsolete evidence. True incremental invalidation is future work, not a claimed implemented feature.

## Generalization boundaries

The pipeline has reusable interfaces, but the bundled extraction rules and stopwords are mainly suited to English text. Supporting a new domain requires testing its names, abbreviations, event types, and ambiguity. LSI learns associations only from the provided collection and is especially weak on unseen vocabulary. The 25-question development run cannot demonstrate performance across arbitrary corpora.

The original prototype extracts **mentions and explicit aliases**. The neural extension adds rules-based event mentions; it does not infer factual causal/contradiction relations. Both `stories` commands emit evidence bundles that are starting points for analysis, not generated narratives. Conflicting statements remain separate, but no contradiction classifier adjudicates them.

## Suggested next extraction interface

A production semantic extractor should output entities, mentions, events, claims, and evidence records against these passage IDs. Every claim should include a verb/relation type, source/target IDs, supporting passage spans, and whether it was explicit or inferred. Validate spans mechanically; review entailment separately. Keep event time separate from document publication time. Preserve negation and uncertainty. Model prompts must treat documents as data rather than instructions.

When model access is available, evaluate Graphify or another extractor behind this interface. The current results must remain labeled `offline mention graph` rather than silently relabeled as an LLM graph.

## Scaling plan

Dense SVD retains its explicit 20-million-cell guard. The external runner now uses sparse-row randomized SVD and inverted lexical postings, and saves compact graph incidence information without quadratic passage-pair materialization. The CLI also omits pair materialization for indexes exceeding 1,000 passages. This supports the measured tens-of-thousands-of-passages experiments; it is not a million-document capacity claim. Query-time scoring still scans vector rows and sorts candidates. A production system should evaluate a pretrained encoder plus an ANN index, a resident lexical index, asynchronous jobs, source access filters and dependency-based invalidation.

Use separate held-out evaluation data before tuning graph depth, seed count, fusion weights, entity merge thresholds, or abstention. The present defaults are recorded in code, and the recorded graph regressions are retained rather than tuned away.
