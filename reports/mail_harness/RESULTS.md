# Email/media harness: implementation and controlled measurements

The harness now parses email, preserves explicit conversations and attachments, indexes OCR and timestamped speech/frame text, and supplies a connected agent with bounded evidence and persistent cited notes. The real extraction and MCP integration checks passed. This is a tested prototype; an unknown real deidentified mailbox still needs its own evaluation.

**Reproduction:** source [5046a78](https://github.com/avahsueh1/indexing-workflow/commit/5046a78a8caa4b767ca43c8e478f25d164e30f7f), successful [media workflow run 46214595896](https://github.com/avahsueh1/indexing-workflow/actions/runs/46214595896), [metrics](metrics.json), [artifact validation](VALIDATION.json), and [environment](environment.txt). The workflow ran all **72 repository tests**, including 23 focused email/harness tests, the existing connection demo smoke, real OCR/ASR/caption extraction, saved-artifact validation, and the official MCP client.

## What was exercised

| Requirement | Implemented behavior | Evidence and boundary |
| --- | --- | --- |
| Email context | EML, mbox and JSON imports; explicit reply/reference and attached-message links; reported UTC dates; original From/To/Cc values; bounded parent/later-reply context | Terse replies and a superseded decision appear with their surrounding messages. Missing parents and dates remain unknown; subjects do not invent threads. |
| Quoted copies | Plain-text quote markers, common English reply headers, HTML blockquotes and common Gmail quote containers; quoted spans retained outside ordinary search; exact excerpt deduplication | Focused tests verify quote offsets and exclusion. Custom formats, languages and paraphrased forwards can still escape the rules. |
| Deidentified mail | Exact stable placeholder keys within one scope; no identity keys for generic redactions; separated collection scopes | Names, stable IDs and generic-redaction variants pass the controlled cases. All variants retain useful headers/project IDs, so this does not prove success after arbitrary context removal. |
| Pictures | Real Tesseract OCR; optional local BLIP descriptions; original hash and owning message; actual MCP image preview | OCR recovered the generated slide text. Caption inference ran, but misread a number. Descriptions remain separately labeled and unverified. |
| Videos | Real FFmpeg frame sampling and Faster-Whisper transcription; source timestamps, delayed-audio offset and coverage metadata | Narrated and silent videos both yield useful evidence. Later visual changes appear at sampled seconds 5–7. Sparse sampling may miss brief events. |
| Agent workflow | Eight MCP tools, agent instructions, bounded calls/output, scoped source opening, citation checks and persistent notes | Official MCP client passed initialization, discovery, search, opening evidence, saving/recalling cited memory and receiving actual image content. No answering LLM was evaluated or automatically invoked. |
| Memory and reuse | Parsed-file cache, media cache, persisted FTS5 index, query cache, compact references for already delivered excerpts, cited unverified notes | Unchanged reimports perform no parsing/OCR/ASR; new identical attachments reuse extraction. New/changed/deleted sources invalidate old notes. Notes are hints, not certified answers. |

The new email retriever uses indexed BM25 plus explicit message/attachment context. It does not reuse the experimental event checker's acceptance decisions, or claim a graph-search improvement over all prior retrieval methods. Earlier news/science experiments remain unchanged.

## Collection and protocol

There are **65 generated messages per variant**, with the same underlying content in named, stable-pseudonym and generic-redaction forms. These are three variants of one collection, not three independent datasets. The saved final pseudonym collection has one extra message from the attachment-cache experiment. The final snapshot contains 196 message instances, 260 evidence units and 13 attachment associations.

The fixture combines a shipping-label decision and correction, meeting confirmation, isolated generic labels, quoted copies, duplicate body text, 50 administrative distractors, a controlled instruction-injection string, an image attached twice, a narrated video, a silent video and an mbox message. Media is generated text imagery and synthetic English speech, not natural photography or noisy meetings.

Eight authored questions are evaluated in each variant with 2,000- and 8,000-character search packets: **48 retrieval settings**. Gold questions and required evidence groups live outside the imported directories. They cover terse-reply context, changed decisions, a two-message confirmation, image OCR, speech, later video-frame text, mbox retrieval and a generic-label lookup.

The fixed expansion policy always opens the first retrieved message's bounded thread once. It does not consult the gold labels to choose a tool or stop. A separate three-call policy—compact search, first-hit thread, repeated search—compares session deduplication on/off in 48 tool sessions. These scripted sessions measure tool behavior, not autonomous agent decision quality.

## Retrieval and text-context size

Tokens use tiktoken cl100k_base on serialized tool responses. The full-corpus comparison contains all decoded email bodies and extracted attachment text, including copied material, without the rich per-excerpt metadata. It is a naive “include the entire test mailbox” baseline, not an optimized competing retrieval system.

| Variant | Search budget (characters) | All evidence in search | All evidence after one thread call | Mean search tokens | Mean search + thread tokens | Full-corpus tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| named | 2,000 | 5/8 | 8/8 | 500.1 | 1994.1 | 4295 |
| named | 8,000 | 8/8 | 8/8 | 2316.4 | 3810.4 | 4295 |
| pseudonym | 2,000 | 5/8 | 8/8 | 505.5 | 2017.5 | 4300 |
| pseudonym | 8,000 | 8/8 | 8/8 | 2365.6 | 3877.6 | 4300 |
| generic | 2,000 | 5/8 | 8/8 | 490.5 | 1982.8 | 4312 |
| generic | 8,000 | 8/8 | 8/8 | 2329.6 | 3821.9 | 4312 |

Across variants:

- Compact search alone averages **498.7 tokens**, but gets every required group for only **15/24 case instances**. Do not claim its approximately 88% context reduction preserves full evidence coverage.
- Compact search plus one thread call gets all groups for **24/24 case instances**, averaging **1,998.1 tokens** against **4,302.3** for the full corpus: **53.6% less delivered text context**.
- The default 8,000-character search packet gets all groups for **24/24**, averaging **2,337.2 tokens**, or **45.7% less text context**. It avoids a second tool call for these cases.
- The repeated three-call policy averages **2,496.8 tokens without session deduplication** and **2,206.0 with compact citation references**, a further **11.6% reduction for the same call sequence**. Both retain all required evidence across delivered responses for 24/24 instances.

This is evidence-group coverage over authored cases, not answer accuracy. It does not measure unsupported-question abstention, hallucinations, autonomous agent usefulness, large-mailbox latency or independent real-mail recall. The harness returns not_assessed; the connected agent must explain uncertainty or decline when evidence is missing.

Output characters cap the tool packet; they are not an exact model-token cap. These token measurements count each tool output once and exclude the question, system prompt, tool schemas, agent output, history replay and image tokens. They are not a measured percentage reduction in a provider bill.

## Processing reuse and timings

The first 65-message import took **2.97 seconds** in the recorded CPU run, including three unique media extractions: **17 OCR calls and one ASR call**. A duplicated image reused extraction. Its unchanged reimport took **0.069 seconds**, with six parsed-file cache hits and zero parsing, OCR, ASR or caption work.

The next two variants took about **0.080 seconds each** because their media bytes were identical and reused the first variant's extraction cache. Those are new-message imports with warm media, not three independent cold media measurements. Their unchanged reimports took about 0.063 seconds. Ingestion still reads/hashes input bytes to detect changes; queries use the index.

Adding a new message with the same image changed one message, reused one media extraction, and made zero OCR calls. Query-result cache hits were confirmed on repeated identical queries. Initial measured search times averaged approximately **1.9–4.5 milliseconds** across these small configurations.

Package installation, machine provisioning, the separate caption/timestamp checks and the answering agent's time are not included in the first-import figure. Caption and delayed-audio tests run separately from retrieval timing. There were **zero paid model API calls**; GitHub CPU and host-agent costs were not priced, so total dollar cost is recorded as unknown, not zero.

## Source and model inspection

The pseudonym decision thread contains:

| Source message | Reported time | Decoded body |
| --- | --- | --- |
| choice-1 | Jan 1, 2025, 10:00 UTC | PERSON_12 asks which blue or green shipping label to use for PROJECT_42. |
| choice-2 | Jan 1, 2025, 11:00 UTC | “Yes, use the blue one.” |
| choice-3 | Jan 2, 2025, 10:00 UTC | “Use the green shipping label instead. This supersedes the earlier blue-label decision for PROJECT_42.” |

The source supports a change from blue to green; the terse reply alone does not show the final decision. See exact units 3fc8c415352ecc8fbc52caee0ad81f5c, ccf545336af690b6c2e1f53d550af7d2 and 83a2ed933dd29bff1ed1272b62f5b59c in [extracted_units.json](extracted_units.json). This is an assistant inspection of a generated fixture, not an independent human evaluation.

Tesseract read “PROJECT 42 / DELIVERY GATE C / FRIDAY ARRIVAL.” BLIP described it as “a white background with the words project 2 delivery friday arrival,” losing the digit 4. That error is why captions remain model descriptions and cannot replace original/OCR evidence.

Faster-Whisper produced “The delivery has moved to Gate Charley” at 0–2.84 seconds and “The shipment will arrive on Friday” at 2.84–5.44 seconds. The source speech says Charlie; recognition is approximate. The separate delayed-audio file starts its audio stream at 1.453 seconds, and segment timestamps retain that offset. The silent video yields later-frame OCR evidence without needing audio.

Model revisions and extraction recipes are recorded in metrics. Whisper uses Systran/faster-whisper-tiny at d90ca5fe260221311c53c58e660288d3deb8d356; BLIP uses Salesforce/blip-image-captioning-base at 82a37760796d32b1411fe092ab5d4e227313294b. The full installed environment is saved.

## Validation and next real-data check

The saved-result validator rechecks 653 cited excerpt occurrences, source offsets/hashes, attachment ownership/hashes, time/frame references, packet bounds, evidence-group counts, token counts, repeated-excerpt references and cache measurements. It runs without loading OCR, ASR or caption models:

~~~sh
python -m benchmarks.validate_mail_harness
~~~

It needs tiktoken plus the committed fixture/report files. To regenerate the extraction experiment, follow [MAIL_HARNESS.md](../../docs/MAIL_HARNESS.md). Saved internal IDs and absolute cache paths refer to this CI run; a new import supplies its own current IDs/paths. The originals are in the committed generated fixtures.

The next meaningful evaluation is a representative approved deidentified email sample with independently reviewed questions, including missing headers, inconsistent placeholders, unsupported questions, noisy images/audio and short visual events. Measure source evidence and final agent answers separately. Do not infer removed identities or fill missing context from a plausible story.
