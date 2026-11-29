# Real Lindo pilot: awaiting an approved sample

No real sample is available yet. The committed examples are invented fixtures, and the larger-model comparison does not change that. This protocol is ready for a future approved delivery; it is not a completed real-data evaluation.

## Request to the data owner

> Could you share a small approved Lindo sample through our approved storage location, plus the delivery report? Around 20–50 emails across several complete threads would help, including a few attachments or delivered transcripts and 5–10 questions you would want answered. Please confirm the identity namespace/continuity and whether dates were shifted. I only need the delivered deidentified material, not original identities or their mapping.

Twenty to fifty emails is a suggested starting size, not an existing collection. Prefer representative threads with terse replies, later corrections, repeated names across projects, forwarded quotes, missing context, generic redactions and a role mailbox. Include an available image or withheld-image placeholder and VTT/SRT/plain-text transcripts if present. Lindo's standard delivers transcripts instead of original audio/video.

## Local intake

Keep the sample, indexes, question labels, model outputs and review packets under ignored artifacts/ or an approved external location. Do not commit a mailbox to this public repository. The CI model experiments accept only the committed generated fixtures. They must not be repurposed to upload the pilot.

Confirm the delivered format before conversion: EML, mbox, or the explicit mail JSON schema in MAIL_HARNESS.md. Preserve message IDs, reply/reference headers, available participant names/addresses, dates, attachment ownership and transcript cue times. Record omissions. Do not infer missing headers, fabricate dates, or recover original identities. An export format adapter may still be needed.

Keep evaluation questions outside the imported email directory. Choose scope/namespace from the delivery report; use date-basis unknown until established. For example:

```sh
python -m indexing_workflow.mail_harness.lindo --store artifacts/pilot-index --scope delivery-a --namespace ENGAGEMENT_NAMESPACE --date-basis unknown --source artifacts/pilot/source
```

Inspect the ingestion report for unsupported formats, extraction failures, missing attachments and unresolved references. The command does not establish that a delivery is complete or correctly deidentified. Hosted model use additionally depends on the sample's sharing terms; begin with an approved local endpoint.

## Questions and evaluation

Have the data owner or a separate reviewer author new questions before inspecting model outputs. Include exact lookup, paraphrases, a reply requiring its parent, a corrected decision, a connection across threads, an attachment/transcript question, and questions whose answers are genuinely absent or ambiguous. Preserve those absent/ambiguous cases rather than forcing an answer.

Copy benchmarks/lindo_pilot_question_template.json into an ignored evaluation folder, replace the empty list with the new questions, and store the expected answers/supporting locations separately from model inputs. Split development and final evaluation by whole thread/story so related messages do not leak between the sets. A small pilot is a diagnostic; it cannot establish general accuracy for all mailboxes.

For the same frozen corpus and questions, record full context, retrieval, and reviewed-memory answers. Set identical model/version, sampling and call budgets. Check that full context fits without truncation; otherwise report it as unavailable for that corpus size. Seed notes only from cold retrieval outputs, then review their source support without consulting gold labels before the warm pass. Use MEMORY_REVIEW.md. Keep any unreviewed-memory ablation visibly separate.

Record answer correctness, whether each factual claim is supported by its citations, required-document coverage, unsupported-question decisions, incorrect identity links, actual prompt/output tokens, indexing/query time and known compute/API costs. Include note creation/review costs and fallback rates. Reviewers should see answers in shuffled order without condition labels where practical. Report disagreements and unknown costs. Keep raw traces private; export only approved aggregates.

## Completion criteria

1. Real delivery format and namespace/date policy verified against its report.
2. Thread, alias, quotation and attachment checks pass on representative examples.
3. New questions have independently checked evidence and answerability labels.
4. All available conditions run with complete usage records and source citations.
5. Unsupported claims and false identity joins are reviewed explicitly.
6. Any accuracy or efficiency conclusion states sample size, review status and limits.
