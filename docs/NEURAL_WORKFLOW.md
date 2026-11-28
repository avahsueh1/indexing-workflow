# Pretrained retrieval and grounded graph experiment

This extends the original Graphify-inspired prototype with pretrained retrieval, a relevance reranker, longer passages, and source-backed event candidates. It does not run Graphify itself, use an LLM extractor, or generate verified answers.

```mermaid
flowchart TD
  D["Source documents"] --> P["Passages with source offsets"]
  P --> K["Keyword index"]
  P --> V["Embedding index"]
  P --> G["Entity and event candidates"]
  K --> C["Retrieved candidates"]
  V --> C
  G -. "Optional expansion" .-> C
  C --> R["Optional relevance reranking"]
  R --> E["Cited passages and candidate links"]
  E --> A["Review support for the connection"]
```

The graph supplies candidate connections with source references. Relevance scores help order passages; support for a proposed story still needs a separate review.

## Reproduce

Run from the repository root with Python 3.11. Initial setup requires internet access for public model weights and benchmark files. Model revisions are pinned in [neural_run.json](../benchmarks/neural_run.json); each result records the installed package versions.

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[neural]' 'transformers<5'
python -m unittest discover -s tests -v
python -m indexing_workflow.neural_benchmark run --dataset multihop --mode paragraph
python -m indexing_workflow.neural_benchmark run --dataset multihop --mode packed
python -m indexing_workflow.neural_benchmark run --dataset scifact --mode paragraph
python -m indexing_workflow.neural_benchmark run --dataset scifact --mode packed
python -m indexing_workflow.neural_benchmark run --dataset nfcorpus --mode paragraph
python -m indexing_workflow.neural_benchmark run --dataset nfcorpus --mode packed
```

Use `--output reports/reproduced-neural --artifacts artifacts/reproduced-neural` to retain the recorded results. The workflow in `.github/workflows/neural-benchmark.yml` runs these six jobs on standard GitHub-hosted CPU runners, at most three concurrently, with a two-hour limit per job. It preserves reports on separate results branches. It does not change main automatically. The workflow can also be dispatched from GitHub Actions.

## What each comparison isolates

| Change | Comparison with other settings fixed |
|---|---|
| Pretrained retrieval | BGE dense vs BM25; original LSI remains in the older reports |
| Passage construction | Paragraph vs packed, separately for each method |
| Relevance reranking | Hybrid rerank vs hybrid |
| Conservative graph expansion | Filtered graph rerank vs hybrid rerank |
| Event candidate boost | Event graph rerank vs filtered graph rerank |
| Original graph behavior | Legacy graph vs hybrid with BGE replacing LSI |

All seven methods in a chunk mode share the same corpus and passages. Paragraph mode preserves the old maximum of 160 words per paragraph window. Packed mode joins adjacent short source spans up to 160 words and 400 encoder tokens, splitting a window further when needed. It never crosses document boundaries and retains exact character offsets. Therefore this is a comparison of two passage policies, not exclusively a paragraph-merging ablation: the packed policy also adds a token cap. Encoder truncation counts are recorded.

BGE encodes passages without an instruction, and queries with the model card's retrieval instruction. Vectors are normalized and scored by cosine similarity. Hybrid combines the top 30 keyword and dense candidates with reciprocal rank fusion (constant 60). Reranked methods use the same **20-passage candidate budget** and retain the first 10 results. The MiniLM cross-encoder assigns relevance logits to query/passage pairs. It is not a factual-support model. Its 512-token input cap can truncate long pairs, even when a passage fits the encoder; pair truncation is a remaining measurement limitation of this run.

Filtered graph search expands three hybrid seeds by one hop. It excludes same-document links, common document-level hubs, and expansions lacking query focus. The expanded list is fused with hybrid before selecting the 20 reranker candidates. It can displace useful hybrid candidates, so the graph comparison must include losses. Event graph search adds a fixed 1.5 multiplier when both source spans co-mention the linked entity and the same lexical action category. No settings are selected using the new evaluation scores.

## Entities, events and stories

The conservative graph removes generic roles, scientific headings, time-zone abbreviations and measurement fragments from entity candidates. It checks explicit acronym definitions against their initials, rejects `Date Kickoff (ET)`, preserves complete identifiers such as `25(OH)D`, and strips leading prepositions from names. Valid local definitions are retained as evidence. Unresolved same-spelling mentions can still refer to different entities; this is not a complete entity disambiguation system.

Event records contain a source sentence, character offsets, co-mentioned entity candidates, a lexical action category, negation/uncertainty flags, publication date, and literal date mentions. Participants do not have inferred subject/object roles. Negation and uncertainty use local word patterns; they can miss scope, paraphrases and complex syntax. Sentence splitting and date parsing are also simple rules. No causal or contradiction relationship is inferred.

Story bundles group these event mentions by candidate entity and order them by **publication date**. Publication order is not necessarily event order. Records without publication dates have no established chronological position; adapters should normalize supplied dates to ISO 8601. Event links explicitly do not assert identity between events. An analyst must inspect the cited evidence before presenting a story as established fact.

## Use your own corpus

The query CLI defaults to hybrid retrieval. Packed BM25 led on the news collection; hybrid is a useful starting comparison for scientific collections. Reranking and graph expansion remain explicit options. Choose using your own evaluation set; see [measured findings](../reports/neural/RESULTS.md).

```sh
python -m indexing_workflow.neural_benchmark index path/to/documents --output artifacts/my-neural-index --mode packed
python -m indexing_workflow.neural_benchmark query artifacts/my-neural-index "Which documents describe the recall?" --method hybrid
python -m indexing_workflow.neural_benchmark query artifacts/my-neural-index "Which documents describe the recall?" --method event_graph_rerank
python -m indexing_workflow.neural_benchmark stories artifacts/my-neural-index --limit 10
```

The folder/JSONL input adapters are shared with the original workflow. Use a common corpus namespace only where cross-document links are intended. This English-language model/rule experiment is not evidence of performance on arbitrary languages, tables, OCR, images, legal records or full books. Add appropriate adapters and evaluate those domains separately.

The saved index contains documents, passages, vectors and settings with file fingerprints. Questions, answer text and evidence labels are never indexed. A saved index is rejected if its files or source offsets change. Graphs and BM25 are reconstructed from saved documents/passages when loading; embeddings are reused.

## Evaluation limits

- MultiHop-RAG and SciFact have already been inspected and are development diagnostics. NFCorpus is a fresh collection for this project, with the protocol committed before evaluation. It may have been encountered by pretrained models.
- Retrieval scores count labeled documents within top-k **passages**, not semantically supported facts. NFCorpus frequently has more than ten relevant documents; all-gold coverage is constrained by that ceiling and does not measure a multi-document reasoning requirement.
- The unchanged abstention rule requires lexical presence and 25% query-token coverage in the first three results. Report null recall and false rejection together. SciFact/NFCorpus test qrels do not provide labeled unanswerable questions.
- Exhaustive evaluation shares query encodings and duplicate reranker pairs across variants. Separately measured standalone latency replays the first ten questions per method without these query caches. That small sample does not characterize production tail latency.
- Source offsets are checked mechanically. The 25-connection review separately examines entity identity, useful relationship evidence and whether the actual passages support the requested connection. It is assistant review, not independent human annotation or a corpus-wide precision estimate.
- API charges are zero; CPU/CI costs, model downloads and development/review time are not counted as free.

## Primary references

- [BGE-small-en-v1.5 model card](https://huggingface.co/BAAI/bge-small-en-v1.5): retrieval instruction and embedding use.
- [Sentence Transformers MS MARCO cross-encoders](https://www.sbert.net/docs/pretrained-models/ce-msmarco.html): pairwise relevance scoring.
- [BEIR datasets](https://github.com/beir-cellar/beir/wiki/Datasets-available): NFCorpus archive, published checksum and evaluation split.
- [NFCorpus dataset card](https://huggingface.co/datasets/BeIR/nfcorpus): source attribution and license.
- [Graphify source review](GRAPHIFY_REVIEW.md): inspiration and differences from upstream.
