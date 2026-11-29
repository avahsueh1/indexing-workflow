# Email, media and agent memory harness

This workflow indexes email conversations and attachment extractions locally, then gives a connected agent a bounded evidence packet. It preserves source provenance, stable pseudonyms within a collection, and explicit reply/attachment links. It does not establish factual truth, reconstruct deleted context or recover real identities.

## What runs where

- Python parses messages, stores a SQLite FTS5 index, extracts media, validates citation hashes and enforces tool-output budgets.
- Local pretrained models perform speech recognition and optional image captioning; Tesseract performs OCR.
- Your existing agent decides what to retrieve and reasons over evidence. The harness exposes MCP tools or a CLI. No autonomous LLM or paid model API is automatically invoked.
- [Agent instructions](../agents/email_researcher.md) define evidence inspection, uncertainty and memory behavior. [AGENTS.md](../AGENTS.md) makes these instructions discoverable to repository-aware agents.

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

The persistent store has three distinct layers:

1. Original decoded messages, attachment associations and exact source references.
2. Derived extraction/index caches, keyed by content and extractor/model configuration.
3. Short unverified notes with source citations and a collection revision.

Unchanged input files reuse parsed messages; content/dependency hashes are still checked. Unchanged messages skip reindexing. Identical media reuses extraction. Search uses an indexed BM25 query rather than sending the mailbox to an LLM. Results deduplicate exact text and cap per-message excerpts. Context expansion follows only nearby explicit links. Query results are cached against collection revision and retrieval settings. Repeated identical excerpts are omitted within an MCP session; their citations remain, and open_evidence(repeat_text=true) can request the text again. Notes become stale when any source changes, including new replies that could change an earlier conclusion.

A cache saves processing; rereading cached text still consumes agent input tokens. Targeted retrieval and short packets reduce context size. Memory is useful only when reopening its evidence costs less than rediscovering it. Do not replace citations with an unverified rolling summary.

For now, exact keyword search is the inexpensive default. Semantic reranking, adaptive frame selection, provider prompt caching and improved summary memory are future experiments, not claimed implementations.

## Tests and evidence

~~~sh
python -m unittest discover -s tests -v
python -m benchmarks.mail_harness_experiment --captions
python -m benchmarks.smoke_mail_mcp
~~~

The media experiment additionally needs espeak-ng and DejaVu fonts to generate controlled synthetic audio/images, plus tiktoken for illustrative token counts and the official mcp Python client for the protocol smoke test. It is designed for the Linux CI environment. The core email/store tests also run on Windows.

See reports/mail_harness for measured results. Integration fixtures test mechanics with authored emails and generated media. They are not independent proof of extraction accuracy, agent answer correctness, or performance on an unknown real deidentified corpus.

A vision-capable agent can request inspect_image for an original picture or one sampled video frame. The server sends an actual MCP image content block plus source metadata, with at most two bounded previews per session. These visual inputs have model-specific token costs outside the text-character budget. Transcription timestamps account for an audio stream that starts later than the video.
