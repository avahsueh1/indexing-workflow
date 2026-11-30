# Memory coverage and prompt-size experiment

This protocol is frozen before inspecting its model outputs. It tests a specific failure: a partial memory hit previously prevented source retrieval, leaving a picture question unanswered even though the image OCR was indexed. No approved Lindo sample is available.

## Product change

Memory mode now performs a bounded source search for every question and adds reviewed notes as hints. It does not infer complete coverage merely from a note match. Source search still uses the local index and its revision-keyed cache; it does not send the full corpus to the model. Identical source excerpts already returned by search need not be reopened twice. Other note excerpts are opened at their saved offsets, within the existing character budgets.

The model is instructed to check every question part and request a targeted search or parent context for a missing part while calls remain. This is not a deterministic semantic completeness detector. Initial search can miss relevant material, and the model can still stop too early. Retrieval remains the default.

Agent and MCP note packets retain the note, approval decision and source references. Reviewer identities, timestamps and detailed rationales stay in the stored operator audit. Approval and stale-note rules are unchanged; source citations are still required. This reduces audit overhead, not necessarily total answering tokens after additional source retrieval.

## Frozen conditions

- Previous memory: the complete Python package from commit `4b1737308343269b4475ce6aa84067d229133c40`, loaded under an isolated module name. It uses the old prompt and full review metadata, with initial source search only when memory has no reopened evidence.
- Revised memory: source search plus compact approved hints and the updated coverage/date instructions.
- Retrieval: current source search without memory hints, using the updated prompt.

All three use the same pinned Qwen3-8B Q4_K_M model and llama.cpp binary from `benchmarks/stronger_agent_run.json`, the same corpus, six-result/8,000-character search limit, four-model-call budget, seed 42, 384 output tokens per call, no thinking, and disabled prompt caching. Each question's three conditions share a runner; condition order rotates by question. Six shards distribute questions. This compares workflow versions, not isolated effects of compact metadata, search or prompt instructions. Compute dollars and assistant review labor remain unknown.

## Data and questions

The corpus contains the previous 71 generated messages and five generated-media associations, plus 11 authored stress messages: 82 messages and 105 evidence units. Previously measured OCR/ASR output is reused with source-byte checks; no new extraction quality is claimed.

`benchmarks/memory_coverage_cases.json` contains 20 new authored diagnostics (paraphrases, cross-thread combinations, missing parents, conflicting decisions, ambiguous initials, forwarded copies, withheld attachments and an attachment-only frame question), plus one explicitly labeled known picture/speech regression. This is not an independent human test set, nor a new-corpus generalization benchmark. Questions about existing material are deliberately different from the seed questions; stress threads were absent when those notes were generated. Labels stay outside ingestion and are used only after a model answer is saved.

Reuse only the prior 11 generated notes and their existing nine approvals. Never create notes from these new answers. Note text, exact quote hashes and reviewer decisions stay unchanged. Because evidence IDs incorporate the import path, a fixture-only relocation adapter may map IDs to exactly matching source keys, message IDs, bodies, kinds, text hashes, offsets and media locators. Original fixture bytes are compared with the frozen checkout before evaluation. It is not a facility for transferring trust between real collections. Different parser versions that change decoded source bytes fail closed rather than silently normalizing evidence.

## Scoring and review

Keep literal-pattern, answer-status and required-evidence checks separate from semantic correctness. New groups explicitly accept the known identical booking copy and require the requested exact sampled second. Historical cases and scores are unchanged. A decline label with a guessed answer still fails content review.

Review all saved answers under `benchmarks/agent_review_rubric.md`, including source support, partial answers, false identity joins, chronology, modality and clip times. Identify the reviewer as assistant, not independent human ground truth. Record limitations and per-case decisions; do not edit model answers or retune questions after inspecting them.

Report new questions separately from the known regression, actual server prompt/output tokens (including conversation replay), model calls, query seconds, errors, evidence support and unsupported-question decisions. Startup preflights and review work are separate. A memory hit is not an evidence-coverage measure. Preserve failed runs with unknown interrupted-call usage rather than treating them as zero cost.

## Reproduce

Use Python 3.12 on Linux for the pinned fixture parser. Check out the frozen baseline under `artifacts/coverage-baseline`, install the current package, then run `python -m benchmarks.start_stronger_agent --shard coverage-0` through `coverage-5`. Run one server per host/port. `python -m benchmarks.validate_memory_coverage` validates and aggregates saved shards without calling the model.

Real Lindo testing is still pending the approved sample requested from the data owner. See `LINDO_PILOT.md` for intake and new owner-authored questions.

## Completed run

See [results and limitations](../reports/memory_coverage/RESULTS.md). Inference is frozen at `52bd10e07e830a0de141b5fcd0f3b7c33d5f19a3`. The final excerpt-union correction preserves all 21 revised initial prompts, checked with `python -m benchmarks.validate_memory_coverage --check-current-prompts` on Linux/Python 3.12. That check uses a no-model response only to capture prompts; it contributes no scored answers or performance measurements.
