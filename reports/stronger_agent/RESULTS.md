# Larger-model comparison on generated email evidence

Status: the original 36-answer comparison completed successfully. This is a development experiment on generated fixtures, not an approved Lindo corpus.

The larger model improved the frozen automatic checks, but still produced unsupported chronology and a false cross-project connection. Retrieval used 91.9% fewer answering-model tokens than full context. Warm, unreviewed memory used 18.0% fewer tokens than retrieval; its mean response time changed only from 50.2 to 49.0 seconds on its runner. These observations do not establish production accuracy or end-to-end cost savings.

## Fixed comparison

Same 71 generated emails, 5 attachment associations, 93 indexed evidence units, and 12 authored questions (8 answerable, 4 unsupported/ambiguous). The 21 OCR/ASR units were previously measured from generated pictures/videos and reused with checked source hashes. This run measures a text answering model over those extractions, not fresh OCR, ASR or direct video understanding. Evaluation labels remain outside the index.

The candidate is official Qwen3-8B Q4_K_M, compared with the earlier Qwen3-1.7B Q8_0 run. Both model size and quantization changed. The same question prompts, sampling settings, no-thinking mode and prompt-cache setting were retained. Full context permits one call; retrieval and memory permit four. Every answer in the original comparison actually used one call. Full-context questions were split across four CI runners; retrieval and memory ran sequentially on a fifth. Runner variation and scheduling prevent a controlled timing attribution.

Memory is a warm repeat of the **same questions**, seeded from cold retrieval's actual generated notes and citations. It does not demonstrate transfer to unseen questions. The 8B model produced 11 candidate notes; the 1.7B baseline produced 12. Neither baseline memory condition applied the new review gate.

| Model | Condition | Automatic checks passed / 12 | Mean total tokens | Mean seconds |
| --- | --- | ---: | ---: | ---: |
| Qwen3-1.7B Q8_0 | Full context | 2 | 12,097.8 | 250.5 |
| Qwen3-1.7B Q8_0 | Retrieval | 5 | 990.3 | 15.4 |
| Qwen3-1.7B Q8_0 | Unreviewed memory | 3 | 781.7 | 12.3 |
| Qwen3-8B Q4_K_M | Full context | 7 | 12,120.5 | 1,266.0 |
| Qwen3-8B Q4_K_M | Retrieval | 8 | 978.2 | 50.2 |
| Qwen3-8B Q4_K_M | Unreviewed memory | 10 | 802.3 | 49.0 |

The automatic rubric checks status, literal answer patterns and selected evidence IDs. It is **not semantic accuracy**. See [metrics](metrics.json), [raw answers](answers.json), [baseline metrics](../agent_eval/metrics.json) and [mechanical validation](VALIDATION.json).

## Evidence and answer review

A Codex assistant reviewed all 36 answers using the [precommitted rubric](../../benchmarks/agent_review_rubric.md). The reviewer knew the authored questions and prior results; this is not blinded or independent human evaluation. The [per-answer decisions](assistant_review.json) preserve the rationale.

| 8B condition | Correct answerable content / 8 | Partial answerable content / 8 | Appropriate uncertainty / 4 | Correct/appropriately uncertain with complete support / 12 |
| --- | ---: | ---: | ---: | ---: |
| Full context | 7 | 1 | 2 | 7 |
| Retrieval | 5 | 3 | 3 | 8 |
| Unreviewed memory | 7 | 1 | 3 | 10 |

The final column happens to match the automatic totals, but different cases pass:

- Retrieval and memory both say Violet is the latest plan while labeling the answer uncertain. Missing timestamps make that claim unsupported. The automatic decline counter reports 4/4; the content review finds only 3/4 appropriate declines.
- Full context invents a connection between PROJECT_66's orphan reply and PROJECT_42's gate C delivery. It also answers the room question correctly while citing unrelated shipping-label messages, and cites a terse reply without its parent.
- Full context and retrieval confuse the email date with the requested video timestamp. Unreviewed memory correctly answers with the six-second frame and supplies both picture and speech evidence for the combined-media question.
- Retrieval's room answer adds an ambiguous calendar date; memory's room answer treats message timestamps as exact booking/confirmation event times. The source supports the room and message order, not those precise event-time claims.
- The green-label correction itself explicitly states both the new and previous choice; requiring a second message ID creates an automatic false negative. The copied Cedar booking passage is equivalent source text, though it is not independent corroboration.

## Evidence-reviewed memory follow-up

A separate [completed run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46317081741), frozen at `90960bb1986569db5140d7e2e3d57115e6062ce4`, replayed the exact 11 cold-generated notes and their citations. The assistant approved 9 and rejected 2 after checking their source excerpts and metadata. The [decisions](../../benchmarks/stronger_memory_reviews.json) bind each decision to the exact note hash and citation set; [the review audit](../reviewed_memory/review_audit.json) retains the reopened evidence. No note was rewritten or supplemented with a gold answer.

The rejected image/recording note cited only diagram OCR and made an overbroad no-other-dates statement. The rejected plan-comparison note mentioned Amber without citing that competing message. These are conservative assistant judgments, not independent human labels.

| Reviewed-memory measurement | Result |
| --- | ---: |
| Automatic checks passed | 9/12 |
| Assistant-reviewed complete, correct/appropriately uncertain answers | 11/12 |
| Correct answerable content | 7/8 |
| Appropriate uncertainty on unsupported questions | 4/4 |
| Mean total answering-model tokens | 1,008.4 |
| Total answering-model tokens | 12,101 |
| Mean question seconds | 54.2 |
| Initial memory hits / retrieval fallbacks | 12 / 0 |
| Model calls / startup preflight tokens | 12 / 359 |

See [raw answers](../reviewed_memory/answers.json), [per-answer review](../reviewed_memory/assistant_review.json), [metrics](../reviewed_memory/metrics.json), and [validation](../reviewed_memory/VALIDATION.json). Source changes staled all 11 stored notes; no rejected note was exposed to the answering model.

The reviewed condition avoided the unsupported Violet-as-latest assertion and the extra booking-event timestamps. It lost the gate-C answer: removing the diagram note left speech evidence in memory, any memory hit suppressed initial retrieval, and the model did not request another search. A memory hit is not evidence coverage. The plan response is a safe uncertainty statement, not proof that the system retrieved and compared both undated plans.

Reviewed memory used **3.1% more answering-model tokens than retrieval** and 25.7% more than unreviewed memory. Its prompt includes approval metadata and review rationales as well as the admitted notes, so this is a workflow-policy follow-up, not a filter-only or model-only ablation. Review effort is also unmetered. Cold retrieval plus the reviewed warm pass used 23,839 tokens, already above the projected two-cold-pass total of 23,476 before review cost.

Retain retrieval as the default and reviewed memory as an opt-in experiment. A next development change should test evidence-coverage checks and retrieval for unanswered parts of a question, with compact review metadata; it must be evaluated separately rather than credited to this run.

## Tokens, latency and cost boundaries

The original 8B runs used 145,446 tokens for full context, 11,738 for cold retrieval, and 9,627 for warm unreviewed memory. All are actual server-reported prompt plus completion counts; cached prompt tokens were zero. Five separate startup preflights used another 1,794 tokens and are retained separately.

Cold retrieval plus one warm unreviewed pass costs 21,365 answering-model tokens. Two passes at the measured cold retrieval usage would cost 23,476 tokens: a projected 9.0% reduction before note review. The second cold pass was not measured. Do not present the 18.0% warm-only reduction as end-to-end savings.

Full-context question times ranged from 744.5 to 1,679.9 seconds across runners. Query seconds sum to 16,382.7, but shards overlap, so this is not wall-clock duration. Model download, server startup, corpus preparation and assistant review are outside question timings. No paid model API was called; CI compute dollars and assistant review tokens/labor are **unknown**, not zero. The reviewed follow-up adds its own measured inference usage and unmetered review effort.

## What changed in the workflow

New notes are pending by default. An operator must reopen the exact cited passages and record approval or rejection with a rationale. Default search and memory omit pending/rejected notes. Re-saving a note resets its review; collection changes invalidate earlier notes and approvals. The answering agent has no approval tool.

Approval is a recorded reviewer judgment, not proof of truth or authenticated reviewer identity. The agent still reopens evidence. Retrieval remains the default; memory remains experimental and explicit. See [review commands and limits](../../docs/MEMORY_REVIEW.md).

## Reproduction and real-data status

Cold source: `35b90121bdc0361f339ddf536f63a2fe7fe327e3`; [completed run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46308933093). The result commit is `be364149851036ccddb689b5cc8b4e3da0ca3834`. Model and server SHA-256 values are pinned in [the protocol](../../benchmarks/stronger_agent_run.json) and checked against every saved runtime. [Corpus provenance](PROVENANCE.json) compares every body, media hash and evidence text against the previously audited generated corpus.

Run `python -m benchmarks.merge_stronger_agent` to recompute the original comparison, and `python -m benchmarks.validate_reviewed_memory` to verify the reviewed condition. These checks establish mechanical provenance and accounting, not entailment.

There is **no approved real Lindo sample yet**. The generic PERSON_12-style fixture does not establish performance on delivered synthetic names, shifted dates or real email conversations. The [sample request and pilot protocol](../../docs/LINDO_PILOT.md) are ready; actual Lindo testing and new owner-authored questions remain pending. Keep that pilot's source material, labels and traces out of this public repository.

## Software validation

CI passed on Python 3.10 and 3.12: 108 tests with two optional-dependency skips in each matrix job. Saved baseline, Lindo, event and larger-model checks passed. The reviewed run independently passed its provenance/accounting validator. The official MCP image smoke and new OCR/ASR extraction were not rerun in this iteration; recorded media outputs were reused with hash checks.
