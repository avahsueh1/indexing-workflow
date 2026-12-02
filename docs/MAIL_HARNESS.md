# Email, media and agent memory harness

This workflow indexes email conversations and attachment extractions locally, then gives a connected agent a bounded evidence packet. It preserves source provenance, stable pseudonyms within a collection, and explicit reply/attachment links. It does not establish factual truth, reconstruct deleted context or recover real identities.

## What runs where

- Python parses messages, stores a SQLite FTS5 index, extracts media, validates citation hashes and enforces tool-output budgets.
- Local pretrained models perform speech recognition and optional image captioning; Tesseract performs OCR.
- Your existing agent decides what to retrieve and reasons over evidence. The harness exposes MCP tools or a CLI. No autonomous LLM or paid model API is automatically invoked.
- [Agent instructions](../agents/email_researcher.md) define evidence inspection, uncertainty and memory behavior. [AGENTS.md](../AGENTS.md) makes these instructions discoverable to repository-aware agents.

Parsing, hashing, indexing and traversal are ordinary code. A fixed store and query configuration produce repeatable retrieval; media models use fixed revisions and decoding settings, but their numerical outputs are not guaranteed identical across hardware/library builds. An attached LLM agent may also vary. Persisted extraction results let repeat queries reuse the same recorded evidence.

This is a workflow: Python runs the ingestion/retrieval steps, the MCP server supplies the agent's tools, and Markdown defines how the agent investigates and cites a result. The email graph uses explicit reply/reference/attachment links; it does not run Graphify's semantic graph extractor.

## Install and ingest

Use Python 3.11. From the repository root:

~~~sh
python -m pip install -e '.[mail-media]'
~~~

Install FFmpeg (including ffprobe) and Tesseract on the same machine and ensure they are on PATH. For optional local image captions:

~~~sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[mail-captions]'
~~~

Check dependencies, import a prepared collection, and search:

~~~sh
python -m indexing_workflow.mail_harness --store artifacts/mail-memory doctor
python -m indexing_workflow.mail_harness --store artifacts/mail-memory --scope collection-a ingest path/to/mail --strict
python -m indexing_workflow.mail_harness --store artifacts/mail-memory --scope collection-a query "Which shipping label was chosen for PROJECT_42?"
~~~

Add --captions during ingestion to enable local BLIP image descriptions. Add --no-media for text-only development. Missing extractors or unsupported assets are reported as not processed; --strict returns a failing exit code. Files are preserved even when extraction fails. Initial model use downloads pinned public weights. OCR, transcription, captions, indexes and notes remain local; a connected hosted agent receives whatever excerpts its tools return.

Ingestion reuses unchanged messages and cached media. Rerun it to add or update messages. Messages removed from the same import root are removed from the searchable index; other import roots remain. Source changes invalidate all memory notes in that collection conservatively. Historical blobs/cache files are retained for reuse; this is not secure erasure.

## Email formats and deidentification

Supported: .eml, .mbox, and explicit JSON/JSONL files. Folder imports discover .eml, .mbox, *.mail.json and *.mail.jsonl. Attached .eml messages are parsed as separate messages with a forwarded-attachment link. HTML mail is converted to visible text without fetching remote images or links. Plain text is preferred when both alternatives are present.

A JSON export is a list of messages, or one message per JSONL line:

~~~json
{
  "id": "m2",
  "message_id": "m2",
  "in_reply_to": "m1",
  "references": ["m1"],
  "subject": "Re: PROJECT_42 label",
  "sent_at": "2025-01-01T11:00:00Z",
  "participants": {"From": ["PERSON_12"], "To": ["PERSON_23"]},
  "body_text": "Yes, use the blue one.",
  "attachments": [{"path": "attachments/diagram.png", "mime_type": "image/png"}]
}
~~~

Attachment paths must stay inside the import root. Message IDs, headers and body text are stored as supplied/decoded. Known timezone-aware dates are normalized to UTC; missing or timezone-free dates remain unknown. Thread structure comes from explicit headers/references, not subject-line guesses. Existing quote conventions (greater-than prefixes, HTML blockquotes/Gmail quote containers, English reply markers and common forwarded headers) are recognized; arbitrary languages and custom email layouts need additional adapters.

Stable patterns PERSON_12, ORG_3, PROJECT_42, CASE_7, ACCOUNT_4, PARTICIPANT_5 and USER_6 are exact scoped keys. Generic REDACTED/NAME/UNKNOWN markers never become identity keys. Use separate scopes when pseudonym mappings differ; the same placeholder across scopes is not automatically linked. Other pseudonym formats currently need normalization into these explicit IDs.

The harness expects already prepared/deidentified inputs. It does not anonymize text, image pixels, audio, filenames or metadata. Media must receive the same preparation as email text. Removed identity/context cannot be recovered reliably, and thread gaps must remain explicit.

## Images and videos

- Images: OCR text and optional BLIP captions remain separate evidence kinds. Captions are labeled model_description, not source quotations or verified facts.
- Videos: FFmpeg samples decoded frames with timestamps; OCR/captions are associated with those frames. Faster-Whisper generates time-bounded speech segments.
- Originals stay linked to their owning message and content hash. Duplicate attachments reuse extraction; they do not become independent corroboration.
- Defaults: one frame at least every five seconds, at most 30 frames and 150 seconds processed. These limits bound work and may miss brief visual events. Use --frame-interval, --max-frames and --max-seconds to change them.
- Recognized speech and visible text may be wrong. Sampling does not provide complete visual understanding; review the original image or relevant video interval when needed.

Use the attachment_info tool or the attachment CLI command to inspect extraction status, coverage, local original path and frame timestamps. Offsets in body citations refer to decoded text. OCR/transcript offsets refer to extracted text; the original media is identified separately.

## Connect an agent

A generic MCP configuration for a client that supports local stdio servers:

~~~json
{
  "mcpServers": {
    "mail-evidence": {
      "command": "/absolute/path/to/your/python",
      "args": ["-m", "indexing_workflow.mail_harness", "--store", "/absolute/path/to/mail-memory", "--scope", "collection-a", "mcp"]
    }
  }
}
~~~

Install the package in that Python environment first. On Windows, use the absolute python.exe path and escaped backslashes as required by JSON. This is a configuration example, not an automatically installed connection. Client-specific configuration keys may differ.

Ask your agent: “Follow agents/email_researcher.md. Use the mail-evidence tools to investigate PROJECT_42 and cite the source messages and attachments.”

The eight tools support search, precise excerpts, bounded thread context, stable participant lookup, attachment inspection, bounded image/frame previews, current memory lookup and cited-note storage. There is no send-email, arbitrary shell or network-fetch tool. Default session limits are 20 tool calls and 48,000 output characters. These are tool-context limits, not a guarantee of total LLM token usage or cost.

## Memory and optimization

Saved notes now enter a pending review queue. Default search and find_memory expose only approved current notes. Use the separate [operator review commands](MEMORY_REVIEW.md) to reopen exact citations and record a decision. Approval is a reviewer judgment, not guaranteed truth. Rejecting or resaving a note clears its cached use; a source update invalidates prior reviews. The answering agent cannot approve its own notes through MCP. Agent/MCP packets include the note, approval decision and citations without the full reviewer audit. The optional answering runner searches sources even when notes match, and avoids resending identical excerpts already present. This prevents a memory hit from suppressing search; it does not prove that the retrieved packet covers every part of a question.

The persistent store has three distinct layers:

1. Original decoded messages, attachment associations and exact source references.
2. Derived extraction/index caches, keyed by content and extractor/model configuration.
3. Short candidate notes with source citations, a collection revision, and a separate review state.

Unchanged input files reuse parsed messages; content/dependency hashes are still checked. Unchanged messages skip reindexing. Identical media reuses extraction. Search uses an indexed BM25 query rather than sending the mailbox to an LLM. Results deduplicate exact text and cap per-message excerpts. Context expansion follows only nearby explicit links. Query results are cached against collection revision and retrieval settings. Repeated identical excerpts are omitted within an MCP session; their citations remain, and open_evidence(repeat_text=true) can request the text again. Notes become stale when any source changes, including new replies that could change an earlier conclusion.

A cache saves processing; rereading cached text still consumes agent input tokens. Targeted retrieval and short packets reduce context size. Memory is useful only when reopening its evidence costs less than rediscovering it. Do not replace citations with an unverified rolling summary.

For now, exact keyword search is the inexpensive default. Semantic reranking, adaptive frame selection, provider prompt caching and improved summary memory are future experiments, not claimed implementations.

## Tests and evidence

~~~sh
python -m unittest discover -s tests -v
python -m benchmarks.mail_harness_experiment --captions
python -m benchmarks.validate_mail_harness
python -m benchmarks.smoke_mail_mcp
~~~

The media experiment additionally needs espeak-ng and DejaVu fonts to generate controlled synthetic audio/images, plus tiktoken for illustrative token counts and the official mcp Python client for the protocol smoke test. It is designed for the Linux CI environment. The core email/store tests also run on Windows.

See [measured results](../reports/mail_harness/RESULTS.md) and [artifact validation](../reports/mail_harness/VALIDATION.json). Integration fixtures test mechanics with authored emails and generated media. They are not independent proof of extraction accuracy, agent answer correctness, or performance on an unknown real deidentified corpus.

A vision-capable agent can request inspect_image for an original picture or one sampled video frame. The server sends an actual MCP image content block plus source metadata, with at most two bounded previews per session. These visual inputs have model-specific token costs outside the text-character budget. Transcription timestamps account for an audio stream that starts later than the video.

## Try the committed example

The repository includes generated email/media fixtures, not anyone's mailbox. After installing the media dependencies, run:

~~~sh
python -m indexing_workflow.mail_harness --store artifacts/mail-demo --scope sample ingest data/mail_harness/pseudonym --strict
python -m indexing_workflow.mail_harness --store artifacts/mail-demo --scope sample query "PROJECT_42 shipping label" --max-chars 8000
~~~

For a real collection, use a separate store and a scope that corresponds to one consistent deidentification mapping. Preserve Message-ID, In-Reply-To, References, available dates and attachment ownership during export whenever the data-sharing rules allow it. If the deidentification method is unknown, do not assume placeholders from separate exports share an identity mapping.

## Next optimization experiments

1. Measure evidence recall and answer support on a small representative deidentified mailbox before scaling. Include removed headers, ambiguous replies, duplicate forwards and missing attachments.
2. Compare the inexpensive lexical index with the existing repository's neural retrieval approach on paraphrases and vocabulary mismatches. They are separate implementations today; semantic fallback is not wired into this mail harness.
3. Select video frames around scene changes or a retrieved time interval, then compare missed evidence against fixed sampling. Sampling more often increases OCR and visual-token work.
4. Consider thread summaries with source dependencies. The current memory invalidation is conservative: any collection update makes all old notes stale. A narrower invalidation policy must still catch new replies that contradict an earlier conclusion.
5. Measure the connected agent's actual input/output and image tokens, latency and billed cost. Local text-token estimates do not measure that bill, and provider prompt caching has separate rules.

## Primary implementation references

- [Python email message parsing](https://docs.python.org/3/library/email.message.html)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
- [Tesseract command-line use](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html)
- [FFmpeg filters and timestamps](https://ffmpeg.org/ffmpeg-filters.html)
- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper)
- [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and [tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

## Optional constrained evidence search

The ninth MCP tool, `search_required_evidence`, searches by explicit project ID, evidence kind, optional attachment type and clip time. The answering runner can enforce caller-supplied requirements with `--requirements`. Read [usage and limitations](EVIDENCE_REQUIREMENTS.md); this is structural checking, not semantic verification. Current tests use synthetic mail only; client data stays on approved machines for future in-place Ventoux evaluation.
