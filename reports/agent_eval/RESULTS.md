# Answering agent: measured savings and reliability limits

Retrieval substantially reduced actual model tokens, but this small answering model is not reliable enough for unattended conclusions or trusted memory. Warm memory saved additional tokens and lost the only correct unsupported-question decision. These results support the harness's efficiency; they do not establish production answer quality.

[Completed run](https://github.com/avahsueh1/indexing-workflow/actions/runs/46225956919), measured source commit 20c67d4db6c041cafb4e017e4c792a2793137851. Model: pinned Qwen3-1.7B Q8_0, llama.cpp b12843, two CPU threads. Twelve authored questions were asked in three conditions against the same 71 generated messages, five attachment associations and 93 evidence units. Eight questions have answers; four deliberately lack sufficient evidence.

| Condition | Mean actual prompt + output tokens | Mean seconds/question | Automatic rubric passes | Correct unsupported decisions |
| --- | ---: | ---: | ---: | ---: |
| Full context | 12097.8 | 250.5 | 2/12 | 0/4 |
| Retrieval | 990.3 | 15.4 | 5/12 | 1/4 |
| Warm memory | 781.7 | 12.3 | 3/12 | 0/4 |

Retrieval used **91.8% fewer tokens** than full context. Warm repeat questions used **21.1% fewer tokens** than retrieval, after a cold retrieval pass had created the notes. The cold pass cost **11,884 tokens** for 12 questions; its warm repeat cost **9,380**. Together that is **21,264**, versus **23,768** for two retrieval passes: **10.5% fewer tokens across those two uses**. This is a repeat-question workload, not a claim about new questions.

The full-context condition used 145,174 tokens. All 36 attempts together used 166,438, excluding the separately saved startup preflight. Every attempt used one model call: the live model never requested a follow-up tool action, although retrieval/memory allowed up to four calls. Multi-turn mechanics are unit-tested; this run does not validate a capable adaptive search policy.

## What the scores mean

Automatic passes require a status decision, literal answer patterns and prescribed citation groups. **They are not general answer accuracy.** [The assistant review](ASSISTANT_REVIEW.md) examines all 36 answers and their quoted sources. It found rubric false negatives: a correction can itself support both the new and replaced label; an equivalent copied booking statement can support the room; phrasing such as “gate ... is C” and “end_seconds: 6.0” misses narrow patterns. These observations are reported without retuning the frozen scores. Independent human review remains pending.

The serious failures are substantive:

- All three conditions invented a **$150 courier payment** absent from the cited text.
- All three invented a route for a reply whose parent was missing.
- All three chose a “latest” plan without dates establishing chronology.
- Retrieval correctly rejected the generic-redaction identity link; warm memory instead associated those unknown people with **PERSON_31** from unrelated project notes.

Valid citations alone did not prevent those mistakes. The 54 cited excerpts passed source/hash checks, yet some citations were irrelevant or did not entail the answer. At least three cold notes contained clearly unsupported conclusions, and memory repeated them.

## What works and what remains experimental

The runner connects an actual model to bounded search/open/thread/memory tools, persists short source references, records real per-call usage, and rejects unseen citations. All 12 generated notes became stale after a new contradictory email was added. The current runner also rejects answers if it observes a collection revision change during inference; this guard was tested separately after the frozen model run.

The CLI now defaults to retrieval. Memory reuse requires --mode memory, and note creation requires --save-note. Answers and notes remain unverified model outputs. Python enforces provenance and budgets; it does not independently verify semantic support. A more capable answering agent and independently validated support/abstention checks are needed before unattended use. Do not repair these results by relabeling unsupported claims as facts.

The separate [Lindo integration results](../lindo_agent/RESULTS.md) test synthetic contact names, role mailboxes and delivered transcripts. The generic token corpus here is not a real Lindo export.

## Measurement boundaries

- Gold questions, patterns and source labels stayed outside the index and model input.
- The model and sampling configuration were fixed; one run does not measure variance across seeds or models.
- Tokens are backend-reported prompt/completion usage, including conversation replay. Provider prompt caching was disabled.
- Full context received all indexed excerpts and one final-answer call; retrieval/memory could use up to four calls. All actually stopped after one call.
- All cold questions finished before memory was seeded. Notes came only from model text and valid citations, without filtering by correctness or gold scores.
- The answerer consumed text. It reused 21 previously measured real OCR/ASR units after checking their source bytes and attachment ownership. It did not inspect pixels/audio directly or rerun extraction.
- Query timing excludes initial indexing, model download, server startup and the preflight. Local CPU execution made zero paid model API calls; actual compute/billing cost is **unknown**, not zero.
- These are development fixtures authored with the workflow. Real deidentified mail, actual export manifests, language diversity and independent held-out questions remain untested.

## Artifacts and checks

[Metrics](metrics.json), [answers and source citations](answers.json), [compressed requests/responses](traces.jsonl.gz), [memory seeds](memory_seed.json), [source units](source_units.json), [runtime hashes](runtime.json), [preflight](preflight.json), and [artifact validation](VALIDATION.json) are preserved. Run python -m benchmarks.validate_agent_eval to recompute usage and grading and verify quoted source spans without an LLM.

The first [failed protocol run](../agent_eval_failed_v1/README.md) returned no valid answers because answer fields were optional in its output schema. The second [runtime failure](../agent_eval_failed_v2/README.md) passed a live protocol check and timed out on its first full-context request. Both are retained; their token/timing records are not mixed into the successful comparison. The interrupted request's usage is unknown.

Implementation CI ran 98 tests with two optional checks skipped (Pillow and the pinned spaCy model). The relevant Windows mail/agent/Lindo subset passed 47 tests earlier, including the available Pillow check. This verifies implementation behavior, not model truthfulness.
