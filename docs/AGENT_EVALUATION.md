# Run an answering agent with the mail harness

Memory now requires a separate [evidence review](MEMORY_REVIEW.md) before default reuse. New notes are pending; --mode memory combines bounded source search with approved current notes, even when memory matches. Repeated identical excerpts are not sent twice; detailed review metadata stays outside model context. --allow-unreviewed-memory is an explicit experimental override. Historical benchmark results below used unreviewed notes and remain unchanged. See the [larger-model results](../reports/stronger_agent/RESULTS.md), [protocol](STRONGER_AGENT_EVALUATION.md) and [pending real-data pilot](LINDO_PILOT.md).

The [memory coverage experiment](MEMORY_COVERAGE_EXPERIMENT.md) compares the previous policy with source search plus compact notes on new questions and stress cases. The change does not guarantee that the model will recognize every missing question part.

The local runner's model instructions are the SYSTEM string in indexing_workflow/mail_harness/agent.py. The separate agents/email_researcher.md guides external MCP agents; editing that Markdown alone does not change this runner's prompt.

The agent can answer a question, choose follow-up searches or thread reads, cite exact evidence, and save a short note for later questions. Python controls access and budgets; the language model selects follow-up actions and writes the answer.

The earlier experiment measured retrieval packets. This evaluation measures actual model requests and generated answers, including repeated conversation history.

This is a workflow with both code and model instructions. Python enforces collection boundaries, citation checks, cache invalidation and call limits. The model chooses actions and generates text; those outputs are not guaranteed deterministic. The experiment fixes the model, seed and sampling settings for reproducibility, without promising identical output across machines or inference versions.

## What is connected

- A llama.cpp-compatible local Chat Completions endpoint supplies the model.
- The agent calls the same EvidenceStore and ToolSession implementations used by the existing MCP server. It runs in process; it is not a new MCP client.
- A compact view gives the model short E0001 evidence refs and M001 message refs. The saved trace maps them back to exact source citations and hashes. This alias catalog is indexed once per collection revision and persisted in SQLite; ordinary repeat questions look up only selected refs. The first use after an index update builds the catalog.
- Python performs one initial search. The model may request more searches, exact excerpts, thread context or current memory before answering, up to four model calls by default.
- Memory mode looks for up to two current notes and reopens their cited sources before providing them to the model. Notes are unverified; sources still decide the answer.
- Model actions cannot execute shell commands, send email, fetch URLs or change files. The configured model endpoint is chosen by the operator, never by source text.

An existing MCP-capable agent can still use the eight tools documented in [MAIL_HARNESS.md](MAIL_HARNESS.md). This new runner makes a local model usable without configuring a separate chat application's MCP settings.

## Use your own indexed mail

First ingest your collection using [the mail harness instructions](MAIL_HARNESS.md). Start a compatible local inference server on a free localhost port. The experiment uses port 8765 and the alias mail-agent.

On Windows, the following PowerShell commands start the exact CPU model used by the experiment. Run them from the repository root; keep this terminal open while using the agent in a second terminal. The download is approximately 1.8 GB. The server is bound to localhost.

~~~powershell
New-Item -ItemType Directory -Force artifacts/agent-runtime | Out-Null
Invoke-WebRequest 'https://github.com/ggml-org/llama.cpp/releases/download/b12843/llama-b12843-bin-win-cpu-x64.zip' -OutFile artifacts/agent-runtime/server-win.zip
if ((Get-FileHash artifacts/agent-runtime/server-win.zip -Algorithm SHA256).Hash.ToLower() -ne '53cc9a5e7a796398a86b0665ff07a360735ad070ee13e4fdd69f68950ff1b44c') { throw 'Server archive hash mismatch' }
Expand-Archive -LiteralPath artifacts/agent-runtime/server-win.zip -DestinationPath artifacts/agent-runtime/server-win -Force
Invoke-WebRequest 'https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf' -OutFile artifacts/agent-runtime/model.gguf
$mailAgentServer = (Get-ChildItem artifacts/agent-runtime/server-win -Recurse -Filter llama-server.exe).FullName
& $mailAgentServer -m artifacts/agent-runtime/model.gguf --host 127.0.0.1 --port 8765 --alias mail-agent -c 16384 -np 1 -t 2 -ngl 0 --jinja
~~~

The Python client disables model thinking per request. The Windows server instructions use the published official archive; the model evaluation itself ran on Linux. Python agent/store tests also run on Windows.

Retrieval is the CLI default. Memory reuse requires --mode memory, and saving a model note requires --save-note. The small model can make unsupported identity claims even with valid citations; treat its conclusions and saved notes as candidates for review.

With the server running:

~~~sh
python -m indexing_workflow.mail_harness.agent --store artifacts/mail-memory --scope collection-a --endpoint http://127.0.0.1:8765/v1 --model mail-agent --mode retrieval --output artifacts/first-answer.json "Which shipping label was approved for PROJECT_42?"
python -m indexing_workflow.mail_harness.agent --store artifacts/mail-memory --scope collection-a --endpoint http://127.0.0.1:8765/v1 --model mail-agent --mode memory --save-note --output artifacts/reusable-answer.json "Which shipping label was approved for PROJECT_42?"
~~~

The JSON output includes the answer, source citations, tool calls, model requests/responses, actual prompt/completion token counts, errors and timings. semantic_verification is not_independently_verified: the model's supported status is its own decision, not a verified fact. Keep private traces in ignored artifacts/. Unknown or unseen citations fail validation; they are not silently replaced. If the runner observes a collection revision change during inference, it rejects the answer and does not save a note; the completed model call still counts toward usage.

The endpoint must support llama.cpp's structured JSON output, seed, chat_template_kwargs and cache_prompt options and return usage counts. Other providers may require an adapter. API-key environment-variable support is available through --api-key-env; do not put a key in the URL. Remote endpoints must use HTTPS. The local text model tested here consumes extracted OCR/transcript text; it does not directly reason over pixels or audio.

## Reproduce the controlled model evaluation

Use Python 3.12+ on Linux:

~~~sh
python -m pip install -e .
python -m benchmarks.start_agent_eval
python -m benchmarks.validate_agent_eval
~~~

The launcher downloads the pinned public CPU inference server and model listed in benchmarks/agent_eval_run.json, verifies the server archive hash, records the model file hash, starts a localhost-only server, runs the evaluation and stops that server. The model download is approximately 1.8 GB. The launcher is Linux-specific; the ordinary agent runner is portable.

The question set is benchmarks/agent_eval_cases.json. The original mail fixture has 66 messages in its final pseudonym version; five additional generated messages cover missing references, undated conflicts and a stable participant appearing in separate projects. The agent sees all 71 messages as eligible evidence. Expected answers and evidence labels are not indexed or sent to the model.

The evaluation reuses recorded real OCR/ASR extractions from reports/mail_harness, verifying the original attachment bytes and ownership. It does not rerun recognition or include extraction time in answering latency.

Three conditions receive the same questions, model and source material:

| Condition | Initial context | Saved answering memory |
| --- | --- | --- |
| full_context | All indexed source excerpts, including labeled quotes and duplicates | None |
| retrieval | Bounded search results; model can request more evidence | None |
| memory | Notes generated by the earlier retrieval answers, with their source citations reopened; falls back to search if none | Available |

Cold full-context/retrieval order alternates by question. All cold questions finish before notes are created. Note creation uses the model's own optional memory_note and valid visible citations, without looking at the expected answer or evaluation score. Incorrect notes are therefore possible and remain part of the experiment.

Memory is a repeat-question condition with an up-front cost: the prior retrieval answers created its notes. Report that warm-up cost separately; one repeat does not erase it. This experiment does not establish savings for new unrelated questions.

## Reading the results

[The results report](../reports/agent_eval/RESULTS.md) distinguishes automatic pattern/decision/citation checks from an assistant review of answers. Automatic matching is not a general entailment judge or independent human evaluation. The questions and added source examples were authored for development.

Each model call's backend-reported prompt and completion tokens are saved. Totals include system instructions, JSON output requirements and replayed history. Provider KV prompt caching is disabled in this experiment, so persistent answering memory is measured separately from prompt caching. Dollar cost remains unknown for local CPU execution; zero paid model API calls does not mean computing was free.

The model has a maximum output length per call and a bounded call count. These controls do not guarantee a provider spending cap. A source-citation hash confirms where text came from, not whether the generated answer follows from it.

## Lindo and real-data status

Section 5 was successfully fetched and reviewed. Lindo uses consistent synthetic names and contact addresses; continuity across generations depends on the engagement, and delivered raw audio/video is replaced by transcripts. The opt-in [Lindo profile](LINDO_COMPATIBILITY.md) adds scoped contact aliases, explicit date interpretation and VTT/SRT cue ingestion. The generic PERSON_12 answering benchmark is separate from these compatibility tests.

Real deidentified email validation is pending an approved sample and the delivery manifest/report. The synthetic corpus and local text-model results do not establish production reliability. A real-data review should separately assess answer correctness, source support, appropriate uncertainty, alias collisions, lost thread headers and media recognition errors.

