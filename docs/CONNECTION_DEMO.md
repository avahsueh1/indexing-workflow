# Try the connection explorer

The demo searches your documents and shows proposed relationships beside exact source passages. It can optionally assess one statement you supply. It does not generate an answer to a broad question or establish that two reports describe the same event.

Start with the [measured results](../reports/connections/RESULTS.md) and [25 reviewed connections](../reports/connections/CONNECTION_REVIEW.md). The default has no model checker; enable it explicitly below. Model assessments remain review candidates.

## Start with the included collection

Use Python 3.10 or newer and run commands from the repository root. If you already cloned this repository, pull main first.

```sh
git clone https://github.com/avahsueh1/indexing-workflow.git
cd indexing-workflow
python -m venv .venv
```

Activate on Windows PowerShell with `.venv\Scripts\Activate.ps1`, or on macOS/Linux with `source .venv/bin/activate`.

```sh
python -m pip install -e .
python -m indexing_workflow.connection_demo index data/connections/documents.jsonl --output artifacts/connection-demo
python -m indexing_workflow.connection_demo serve artifacts/connection-demo
```

Open **http://127.0.0.1:8765**. Try `What do the reports say about Mira Foundation?`. Search-only mode returns unverified shared-mention candidates. Entering a statement without enabling a verifier returns `not_assessed`; it does not verify the statement.

The bundled collection contains 60 clearly fictional documents and six short NASA source-derived notes. It is a small demonstration, not a new full-article benchmark.

## Enable statement checking

Stop the server with Ctrl+C. Install the local model dependencies, then restart with `--verifier nli`:

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[connections]"
python -m indexing_workflow.connection_demo serve artifacts/connection-demo --verifier nli
```

The first run downloads the pinned DeBERTa natural language inference (NLI) model. Try:

| Search | Optional statement | What to inspect |
|---|---|---|
| Ingenuity mission flights | Ingenuity completed 72 flights on Mars. | Two citations may agree while the model assesses only one confidently. |
| OSIRIS-REx sample | OSIRIS-REx returned its Bennu sample to Earth on September 24, 2022. | The passages report 2023 and should refute the statement. |
| OSIRIS-REx Bennu sample | OSIRIS-REx found living bacteria in its Bennu sample. | Missing evidence should remain insufficient. |
| Mira Foundation resignation | Elena Voss resigned as president of Mira Foundation. | Known failure: unrelated staff threats produce false conflicts. |

Use a single, concrete statement. Search terms and the supplied statement both affect retrieval; gold answers and evidence labels are never indexed. The model checks passage/statement entailment and contradiction, not real-world truth. Its softmax score is not a calibrated probability.

## Use your own documents

A folder can contain UTF-8 `.txt`, `.md`, `.html`, or `.htm` files:

```sh
python -m indexing_workflow.connection_demo index path/to/documents --output artifacts/my-connections
python -m indexing_workflow.connection_demo serve artifacts/my-connections --verifier nli
```

Each subfolder becomes a separate corpus namespace. Connection candidates never cross namespaces. To connect documents throughout a collection, keep them in one folder or supply JSONL with a shared `corpus` value:

```json
{"id":"report-001","corpus":"my-project","title":"Report title","text":"Full source text goes here.","source_url":"https://example.org/report","source_type":"user_input","published":"2025-01-03"}
```

The evaluation uses English text; other languages and extraction formats have not been validated. Use one object per line and unique IDs. Required fields are `id`, `corpus`, `title`, and `text`; the remaining fields are optional. Use ISO publication dates. Preserve a source URL where possible. Convert PDF, Word, slides or audio using an appropriate parser first. Offsets refer to the extracted text, not PDF page coordinates or original HTML bytes.

Save model-backed results as JSON and standalone HTML:

```sh
python -m indexing_workflow.connection_demo query artifacts/my-connections "Your search" --claim "A specific statement." --verifier nli --json artifacts/result.json --html artifacts/result.html
```

Open the HTML in a browser. JSON includes the exact cited text, document ID, character offsets, content hash, model scores, and provisional relation. Results contain at most ten passages, normally at most two from a document. The query CLI accepts `--max-per-document 1`, `2`, or `10`; the browser uses two.

## Optional pretrained hybrid search

The initial demo uses BM25 keyword search. To combine BM25 with BGE embeddings, build a separate hybrid index:

```sh
python -m indexing_workflow.connection_demo index path/to/documents --output artifacts/my-hybrid-connections --hybrid
python -m indexing_workflow.connection_demo serve artifacts/my-hybrid-connections --method hybrid --verifier nli
```

Install `.[connections]` first. This downloads the pinned BGE model as well. Hybrid query mode requires an index built with `--hybrid`; it fails explicitly if embeddings are missing. The benchmark compares methods within the same passage policy and candidate depth; word-only and token-aware index builds can differ for long text.

## Read the results carefully

| Output | Meaning |
|---|---|
| shared_mention / unverified | A shared name proposes a connection. |
| corroboration | The model scores both passages as supporting the same supplied statement, or as mutually entailing when no statement is supplied. |
| joint_refutation | Both passages are scored as contradicting the supplied statement. |
| conflicting_accounts | Opposing model assessments; inspect participants, event scope and time. |
| possible_change_or_conflict | Passage-level contradiction with different or missing publication dates; always unverified. |
| insufficient_evidence | No decisive eligible passage among the retrieved results. This is not proof that the whole corpus lacks evidence. |
| not_assessed | No model/statement assessment was performed. |
| publication_sequence | Order of report publication only; it does not establish event chronology. |

Agreement does not establish independent corroboration: the NASA notes, for example, come from the same publisher. The rules-based mention extractor can also miss names: searching Ingenuity retrieves its notes but produces no shared-name pair in the model-free mode. Shared names can refer to different participants or events. The named-anchor guard cannot reliably distinguish a company executive from its staff. Do not use the labels as automated fact judgments.

The fresh benchmark tests explicit statements only. The optional no-statement, passage-to-passage classifier has unit coverage but no measured accuracy benchmark in this release.

## Reproduce the experiments

The [frozen protocol](../benchmarks/connection_run.json), [fresh labels](../benchmarks/connections/questions.jsonl), and [collection description](../benchmarks/connections/README.md) were committed before the model scores were read. Development and held-out groups are separate, but the assistant authored both data and code. The held-out set is a diagnostic, not an independent external evaluation.

```sh
python -m benchmarks.connection_benchmark diversity --dataset multihop
python -m benchmarks.connection_benchmark diversity --dataset scifact
python -m benchmarks.connection_benchmark diversity --dataset nfcorpus
python -m benchmarks.connection_benchmark fresh
python -m benchmarks.validate_connections
python -m benchmarks.smoke_connection_demo
```

The first three commands search all 609 MultiHop-RAG articles, all 5,183 SciFact abstracts, and all 3,633 NFCorpus documents. They vary the per-document cap within a fixed top-100 candidate pool for BM25 and hybrid retrieval. The fresh command checks 50 statements over 66 documents at three caps. Source documents enter indexes before evaluation labels are loaded. Raw downloads and local indexes stay outside Git.

The browser server binds to your machine's loopback address and is a single-user demo. Models run locally after downloading weights; document text is not sent to a paid model API. Saved indexes and exported HTML/JSON contain source text, so share them only with intended readers. Reported API cost is zero; CPU/CI billing, downloads and labor are excluded.
