# Indexing delivered Lindo material

Reviewed [Lindo Data Preparation Standard, section 5](https://lindo.petrarch.co/data-standard#de-identification): version 0.3, revision 3.10, effective 14 October 2026. The evaluation runner successfully fetched it on 28 November 2026 (Pacific time); the fetched HTML SHA-256 was fd09a00138195d170f9305dfc7272e58209291b7985bc1583d3cbedf093b89c1. This is a recipient indexing adapter, not a de-identification system or certification of a delivery.

| Standard requirement | Indexing consequence |
| --- | --- |
| Synthetic names and derived addresses, not only PERSON_12 tokens (5.2; 5.3.9) | Recognize delivered contact names and addresses. |
| Consistency across files; continuity across runs is conditional (5.3.1–7, 5.3.17) | Keep explicit collection namespaces. |
| Role mailboxes are not people (5.3.12) | Preserve mailbox identity separately. |
| Dates can shift per record set (5.10.3) | Do not assume globally comparable dates. |
| Images can be replaced with placeholders (5.7) | Missing visual context stays missing. |
| Raw audio/video is replaced by transcripts (5.7.9) | Index delivered transcripts; do not expect original recordings. |

## Use

Choose scope and namespace from the delivery report. Separate unrelated deliveries; reuse a scope across generations only when continuity is explicitly established. For a replacement generation, reingest the same import location or use a fresh store/scope: importing a different directory adds another source and does not retire the previous directory. The identifier below is illustrative.

~~~sh
python -m indexing_workflow.mail_harness.lindo --store artifacts/lindo --scope delivery-a --namespace engagement-a --date-basis unknown --source data/lindo_demo
python -m indexing_workflow.mail_harness.agent --store artifacts/lindo --scope delivery-a --mode retrieval --output artifacts/lindo-answer.json "What did Mira Talven deliver and approve?"
~~~

The second command needs the local model server described in [AGENT_EVALUATION.md](AGENT_EVALUATION.md). Existing MCP clients can use participant_messages with a full delivered name or address.

The opt-in profile learns exact full contact names from From/To/Cc/Bcc/Reply-To fields, normalizes case and Unicode, and connects explicitly associated addresses. It indexes exact occurrences in unquoted message bodies. This is a contact identity heuristic: a display name can represent an organization, and matching does not prove a person or a shared event. Surnames alone, initials, fuzzy spellings and generic redaction marks are not joined. Conflicting address aliases are excluded. Known role mailbox local parts remain mailbox identities; the role list is deliberately limited and must be checked against real exports. Names appearing only in bodies, scripts without whitespace-delimited full names, and uncertain aliases remain searchable without automatic identity links.

No original-name mapping, private identity registry, secret key or re-identification lookup is required. This profile assumes the operator selected delivered material and the correct namespace; it does not verify Lindo's preparation checks. Changing date interpretation invalidates saved notes. Replacing a namespace requires a separate scope. Source excerpts carry the date basis and its limitations into agent context.

VTT (text/vtt) and SRT (application/x-subrip or application/x-srt) attachments become cited transcript segments with supplied cue times. Plain-text transcripts remain searchable text; timestamps are never invented. Cues are not verified against unavailable recordings. The Lindo profile rejects declared raw audio/video; generic collections retain the existing OCR/ASR/video features. This MIME check is an input-shape guard, not a content screening system.

## Validation and remaining work

Ten focused tests cover names across addresses, quoted copies, namespace isolation, alias collisions, roles, date-policy invalidation, raw-video rejection, cue provenance, malformed timestamps and ordinary collections, and a relevant message beyond the bounded contact fallback. The generated demo is a compatibility fixture, not a Lindo export. Actual delivery manifest/receipt schemas, complex aliases, non-Latin cases, omissions and answer accuracy still need an approved real sample. No production compatibility claim follows from synthetic tests.

The [live model integration check](../reports/lindo_agent/RESULTS.md) answered the synthetic-name and transcript questions correctly but made unsupported claims about a role mailbox and generic redactions. These model failures are separate from the passing index/adapter tests.
