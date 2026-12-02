# Petrarch indexing workflow: current context

Updated December 2, 2026.

- Owner: Ava Hsueh; indexing/search workflow requested by Sudhish Swain. Repository: avahsueh1/indexing-workflow.
- Goal: reusable, bounded evidence retrieval across email threads and attachments, with citations and optional reviewed memory. Python runs the harness; Markdown guides external agents.
- Data constraint confirmed by the team: no client documents may leave approved machines, even deidentified. Continue with synthetic emails. A future Ventoux account may enable in-place testing; no such access or real-data test is claimed.
- Previous Qwen3-8B evaluation: revised reviewed memory used 22.2% more tokens than retrieval on 20 new authored questions and did not outperform retrieval. Retrieval remains default; memory remains experimental.
- Current increment: opt-in explicit source requirements, targeted project/modality/time retrieval, and a supported-answer citation coverage check with bounded retries.
- Synthetic structural diagnostic: 320 emails, 160 authored media-extraction stubs, 36 template-based queries; all evidence retrieved for 24/24 answerable cases versus 12/24 baseline, plus 12 unsampled-time cases correctly left missing. No new LLM, OCR or ASR evaluation was performed.
- Limits: requirements are caller-specified, not automatically decomposed from arbitrary questions; metadata coverage does not prove semantic correctness, chronology, identity continuity or absence.
- Next: varied synthetic threads/attachments and independent questions, then a frozen live-model comparison measuring quality alongside tokens. Test actual client material only inside the approved environment.
