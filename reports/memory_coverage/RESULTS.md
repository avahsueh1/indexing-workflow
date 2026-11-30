# Memory coverage comparison

The revised memory policy fixes the original picture/speech regression, but it is not a token-saving or general answer-quality win. Keep retrieval as the default and reviewed memory experimental. No approved Lindo sample was used.

## New questions: primary comparison

Twenty new authored questions were answered using the same 82 generated emails, five media associations and 105 evidence units. Nine previously approved notes were reused unchanged; no new answers were saved as notes.

| Condition | Automatic checks passed | Strict assistant review passed | Mean answering tokens | Mean query seconds |
| --- | ---: | ---: | ---: | ---: |
| Retrieval | 15/20 | 13/20 | 925.2 | 57.0 |
| Previous reviewed memory | 12/20 | 9/20 | 946.8 | 61.1 |
| Revised reviewed memory | 14/20 | 11/20 | 1,130.8 | 69.8 |

Revised memory uses **22.2% more tokens than retrieval** on these questions. It improves on previous memory's automatic score, but does not beat retrieval. These small, single-seed authored diagnostics are not independent accuracy estimates. The strict review counts are conservative assistant judgments, not human ground truth; see every rationale in [ANSWER_REVIEW.json](ANSWER_REVIEW.json).

The known picture/speech regression is reported separately: revised memory answers both Gate C and Friday with image and speech citations. Previous memory omits the gate; retrieval supplies the values using only an image citation. Across all 21 questions, automatic checks pass 15/21 for retrieval, 12/21 for previous memory and 15/21 for revised memory. Do not use this combined total to claim generalization.

## What changed

- Memory mode always includes bounded source search, even after a memory hit. It does not send the entire corpus to the model.
- Model and MCP packets retain the approval decision and citations; detailed review rationales, reviewer identities and timestamps remain in the operator audit.
- The agent reopens saved quote offsets, preserves distinct supporting slices of the same source, and omits notes whose complete support cannot fit its excerpt budget.
- Instructions ask for targeted follow-up searches or parent messages when a question part is missing. This is not a deterministic completeness detector.

The old package is frozen at `4b1737308343269b4475ce6aa84067d229133c40`; inference used source `52bd10e07e830a0de141b5fcd0f3b7c33d5f19a3`. A subsequent excerpt-union fix adds a regression test. Rebuilding the final code's initial prompts matches all 21 saved revised-memory requests exactly, without another model call.

## Failures found by reading the answers

All 63 answers were reviewed against their cited text, source metadata and the frozen [rubric](../../benchmarks/agent_review_rubric.md).

- The new picture/speech paraphrase still fails in revised memory: both modalities were visible, but the answer gives only Friday. All conditions stopped after one model call, despite having a four-call budget.
- All conditions invent a latest dock approval and a March 4 date for undated dock messages. Valid citation hashes do not establish chronology.
- Retrieval labels a venue answer uncertain while guessing Cedar Room and ORG_82 from unrelated projects. The automatic decline check counts it as a success; content review does not.
- Previous memory imports unrelated label, room and identity facts into new project questions. Revised memory handles the explicit supplier correction and unnamed venue better.
- Revised memory gives the correct text for the two-second video question but cites a four-second frame. The earlier conditions cite six seconds and give the wrong status.
- Revised memory correctly counts one original approval but omits the forwarded-copy citation. Parent-reply answers also omit the required parent citation.
- Smaller review problems include equating an email date with a booking event date, describing a booked meeting as having occurred, and assuming that missing identifiers were necessarily redacted.

The next technical target is explicit evidence coverage by question part, with project, modality and timestamp constraints. Evaluate that separately on additional questions rather than tuning these frozen labels.

## Measurement and provenance

Qwen3-8B Q4_K_M and llama.cpp hashes, seed 42, sampling settings, 384 output-token limit, disabled prompt caching and two CPU threads match the pinned [configuration](../../benchmarks/stronger_agent_run.json). Six runners each answer their assigned questions under all three conditions, rotating condition order. Search limits are identical (six results / 8,000 characters); memory may add cited excerpts, so total supplied context is not identical.

There are 63 actual answering calls, totaling 63,329 server-reported prompt plus output tokens. Six separate startup preflights use 2,484 tokens. There are zero paid model API calls; compute dollars and assistant review labor/tokens are unknown, not zero. Query times include answering/tool work on shared CI CPUs and are not production latency estimates. Indexing and OCR/ASR were not re-benchmarked; 21 previously measured extractions were reused with source-byte checks.

The workflow versions differ in prompt, source-search policy and review metadata. This is not an isolated causal test of any one change. Full context was measured in the [earlier comparison](../stronger_agent/RESULTS.md), not repeated for these new questions.

The original [inference run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46340770669) completed all six batches and passed result validation. Its report push failed because the CI token could not publish workflow changes on a new branch. A [reports-only collection run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46342973009) preserved the same artifacts and verified final-prompt equivalence; inference was not rerun and answers were not edited.

[VALIDATION.json](VALIDATION.json) verifies all 63 condition/question pairs, 101 cited excerpts, source and runtime hashes, original note texts/reviews, answer preservation, token accounting and recomputed scores. [metrics.json](metrics.json), [answers.json](answers.json) and each shard's compressed traces retain the underlying evidence. The code suite ran 114 tests on Python 3.10 and 3.12, with two optional tests skipped.

Use Linux/Python 3.12 to rebuild fixture prompts. A local Python 3.14 mbox parser changed a trailing newline and correctly failed the exact-quote binding check; evidence hashes were not weakened or normalized to hide it.

Actual deidentified-email compatibility, noisy attachments and owner-authored questions still require the approved Lindo sample. The [pilot intake](../../docs/LINDO_PILOT.md) is ready.
