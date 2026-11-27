# Selective Graphify review

Reviewed on November 27, 2026, against `Graphify-Labs/graphify` commit **0f22ae762e3e3d0b689fc7ad2b8192740628413b** on the then-current `v8` branch. These are source observations, not results of executing Graphify. No Graphify source code is vendored in this repository.

| File | Observed behavior | Consequence for this workflow |
|---|---|---|
| [How it works](https://github.com/Graphify-Labs/graphify/blob/0f22ae762e3e3d0b689fc7ad2b8192740628413b/docs/how-it-works.md) | Code uses deterministic parsers; documents/images use a semantic model pass. Graph communities organize dense connections. The documented graph architecture does not require a vector store. | Separate ingestion, extraction, graph construction, and query retrieval; compare graph behavior against ordinary search. |
| [llm.py](https://github.com/Graphify-Labs/graphify/blob/0f22ae762e3e3d0b689fc7ad2b8192740628413b/graphify/llm.py) | `_EXTRACTION_SYSTEM` requests structured nodes, edges, and hyperedges; requires source paths; distinguishes explicit, inferred, and ambiguous relationships; treats input content as untrusted data. The module contains batching, parsing, model backends, and retry machinery. | Source provenance and relation type belong in the data model. Model JSON needs validation. Do not allow source text to act as executable instructions. |
| [dedup.py](https://github.com/Graphify-Labs/graphify/blob/0f22ae762e3e3d0b689fc7ad2b8192740628413b/graphify/dedup.py) | Uses normalization, candidate blocking, fuzzy comparisons, and merging with safeguards. `deduplicate_entities` includes source/collision handling and rejects multi-repository deduplication in that code path. | Entity resolution is a separate design problem. Similar spelling is insufficient evidence for identity. Our acronym ambiguity and generic-name fixtures explicitly audit this. |
| [serve.py](https://github.com/Graphify-Labs/graphify/blob/0f22ae762e3e3d0b689fc7ad2b8192740628413b/graphify/serve.py) | Query term scoring selects seeds, and bounded BFS/DFS constructs graph context. `_query_graph_text` can accept explicitly chosen seed nodes, including seeds supplied by another ranker. | A lexical/vector retriever can choose graph entry points. Expansion must be bounded and assessed against the same retrieval budget. |

## What this experiment borrows

The conceptual separation between extraction and traversal, explicit provenance, and auditable connections. The implementation here is independently written and deliberately small. Its default graph is a **mention graph**, built from literal proper-name/acronym/identifier detection and explicit parenthetical aliases. It does not reproduce Graphify's LLM extraction, code AST parsing, community detection, or semantic relationship inference.

Graphify's confidence labels are useful provenance categories, but an `EXTRACTED` label is not independent verification that the source is true. Likewise, an LLM-assigned confidence number is not automatically a calibrated probability. This prototype avoids assigning fabricated factual confidence.

## Other relevant primary references

- [GraphRAG indexing](https://microsoft.github.io/graphrag/index/overview/): entity/relationship extraction, community reports, and embeddings.
- [GraphRAG local search](https://microsoft.github.io/graphrag/query/local_search/): graph context combined with original text units.
- [GraphRAG global search](https://microsoft.github.io/graphrag/query/global_search/): summaries of communities for collection-wide questions.
- [LightRAG paper](https://arxiv.org/abs/2410.05779): graph plus vector retrieval and incremental ingestion.
- [Reciprocal rank fusion documentation](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion): combining ranked lists.
- [Sentence Transformers retrieval and reranking](https://www.sbert.net/examples/applications/retrieve_rerank/README.html): optional learned retrievers and rerankers.

## How to make a fair upstream comparison later

Use identical full-document snapshots and evidence judgments. Pin the Graphify version, extraction model, prompts, backend settings, and raw outputs. Measure extraction coverage, alias resolution, index time/tokens, retrieval quality, and query cost separately. Map Graphify source references back to the same passage IDs before scoring. Do not substitute upstream marketing token-reduction numbers for accuracy or cost measurements on this collection.

Graphify's model-based extraction was not run here: there were no model API credentials, and model/package downloads were unavailable in the execution environment. That limitation does not affect execution of the committed offline prototype, which was run and evaluated.
