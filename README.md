# Indexing workflow

A runnable experiment for finding and explaining connections across document collections. It compares keyword search, a vector baseline, hybrid search, and graph expansion using the **same passages and 25 evaluation questions**.

Start with the [measured results](reports/latest/RESULTS.md), the [Graphify source review](docs/GRAPHIFY_REVIEW.md), and the [architecture](docs/ARCHITECTURE.md).

## What is included

- 15 short source-derived notes across NASA reporting, retrieval research papers, and technical documentation; every note links its primary source.
- 10 clearly labeled fictional fixtures for aliases, ambiguous names, similar identifiers, contradictions, and evidence spread across documents.
- BM25, latent semantic indexing (LSI), reciprocal rank fusion, and bounded graph traversal.
- A mention graph with exact source spans and explicit acronym resolution.
- 25 development questions, gold evidence groups, 13 audited entity pairs, and saved per-question predictions.
- Reusable file/JSONL ingestion, saved indexes, evidence queries, and story evidence bundles.
- Tests and GitHub Actions checks.

**This is an offline prototype inspired by Graphify, not a benchmark of Graphify itself.** Default semantic retrieval uses corpus-trained TF-IDF + SVD, not pretrained neural embeddings. The optional neural backend is available but was not run in the recorded experiment. There are no API calls or model API credentials required for the default workflow.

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

## Ask a question

```sh
python -m indexing_workflow index --out artifacts/index
python -m indexing_workflow query "Which recall might relate to P-17?" --index artifacts/index
python -m indexing_workflow query "Which recall might relate to P-17?" --index artifacts/index --method graph
python -m indexing_workflow stories --index artifacts/index
```

Hybrid search is the default because the measured graph expansion regressed on this small development set. Select `--method bm25`, `semantic`, `hybrid`, or `graph` to compare. Use `--corpus news`, `research`, `technical`, or `synthetic` to restrict retrieval.

The response returns evidence candidates and source locations. `candidate_evidence` does **not** mean a question has been answered correctly. `insufficient_evidence` is a weak heuristic, not a reliable factual verifier. A graph connection means shared entity mentions; it does not prove causation, agreement, or identical events.

## First measured results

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

For optional pretrained embeddings:

```sh
python -m pip install -e ".[neural]"
python -m indexing_workflow evaluate --semantic neural --model sentence-transformers/all-MiniLM-L6-v2 --out reports/neural
```

This requires downloading model weights or supplying a local model directory. Pass `--revision` with a model commit for reproducibility. The command fails explicitly if the backend is unavailable; it does not silently substitute LSI.

## How to continue the research

1. Read the measured failures and inspect the exact returned passages in `predictions.jsonl`.
2. Add full documents and a separately authored held-out question set.
3. Compare pretrained embeddings and a model-based extractor against this frozen baseline.
4. Improve entity resolution and graph reranking only on a separate development split.
5. Add independent citation-entailment judgments and robust answerability evaluation.

The [Graphify review](docs/GRAPHIFY_REVIEW.md) identifies the upstream code studied and the integration points. The [architecture](docs/ARCHITECTURE.md) distinguishes implemented behavior from the scaling and extraction work still needed.
