# Larger-model repeat and reviewed-memory follow-up

See the [completed results and answer review](../reports/stronger_agent/RESULTS.md). The real Lindo pilot is still awaiting an approved sample.

The repeat uses the official Qwen3-8B Q4_K_M weights, revision 7c41481f57cb95916b40956ab2f0b139b296d974, pinned in benchmarks/stronger_agent_run.json. The previous model was Qwen3-1.7B Q8_0. This changes model size and quantization, so it is a practical comparison, not an isolated parameter-count experiment. A larger model is a candidate for better answers; capability must be judged from the recorded outputs.

Primary model source: https://huggingface.co/Qwen/Qwen3-8B-GGUF. The selected file is about 5.03 GB. The Linux launcher verifies the model SHA-256 and the pinned llama.cpp server archive. It uses local CPU inference in GitHub Actions and makes no paid model API calls. Compute cost is unknown.

## Frozen comparison

The initial run is frozen at commit 35b90121bdc0361f339ddf536f63a2fe7fe327e3. It uses the existing 71 generated emails and 21 previously measured OCR/ASR units from generated slides/narration. No real email or Lindo customer data is accepted by the CI runner. Evaluation answer patterns, answerability labels and required-evidence IDs remain outside the index and model input. The question itself is supplied normally; a warm memory note also retains its associated question.

All 12 questions run in full_context, retrieval, and experimental memory conditions. The initial prompts, call budgets, output limit, sampling settings and source material match the earlier experiment. Full-context questions use one call; retrieval/memory allow four. The full-context work is divided over four runners; a fifth runs all cold retrieval questions, creates notes blindly from those outputs/citations, and then runs all warm questions. Scheduling therefore differs from the earlier alternating serial run. Report per-question latency and aggregate CPU-question time separately from parallel wall time.

The frozen memory arm intentionally uses pending/unreviewed notes to retain the earlier condition. It is not the default behavior of the updated product. Future reruns explicitly opt into this experimental policy. The memory review gate and any reviewed-memory follow-up are separate changes and must not be credited as model-only improvements.

Each shard preserves exact requests, responses, usage, source manifests and citations. The merger checks question/condition coverage, identical source bodies, runtime hashes, raw-answer preservation, citation spans, scoring arithmetic, note provenance and stale-note behavior. Errors/partial runs are retained. An interrupted call's missing usage is unknown, not zero.

Use an isolated checkout of the frozen commit to rerun the recorded original condition. Running these commands at a newer revision tests that revision, including any changed review metadata in prompts; record it as a new experiment rather than silently replacing the frozen results.

```sh
python -m benchmarks.start_stronger_agent --shard full-0
python -m benchmarks.start_stronger_agent --shard full-1
python -m benchmarks.start_stronger_agent --shard full-2
python -m benchmarks.start_stronger_agent --shard full-3
python -m benchmarks.start_stronger_agent --shard retrieval-memory
python -m benchmarks.merge_stronger_agent
```

The commands are sequential locally; the CI workflow runs independent shards in parallel. Do not run several launchers on the same host/port concurrently. The launcher is Linux-specific. It may take substantial CPU time.

## Correctness and memory review

Retain the frozen automatic rubric for comparison, but do not call its pass fraction general answer accuracy. Separately inspect each answer for factual support, sufficient cited evidence, inappropriate identity links, unsupported-question decisions, dates and timestamps. Mark assistant review as provisional; independent human review is not yet available.

For the reviewed-memory follow-up, reopen every candidate note's cited excerpts, assess all its claims without using gold answers to select notes, and approve or reject it through the separate review interface. Never silently rewrite a bad note into the gold answer. Reuse the same model/questions; report fallback retrieval and review overhead. The reviewer may be an assistant, which remains fallible. Changes in prompts or policy must be documented.

The actual Lindo pilot remains pending an approved sample; see LINDO_PILOT.md. Synthetic test success cannot establish production reliability.
