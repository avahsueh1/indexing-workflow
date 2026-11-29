# Live answering on the generated Lindo example

The adapter retrieved the relevant synthetic-name messages and preserved a delivered transcript's cue time. The answering model correctly handled those two supported questions, but it still made unsupported identity claims. This is not production validation.

[Run 46229843950](https://github.com/avahsueh1/indexing-workflow/actions/runs/46229843950), source bca5391e9ac4f9f88806702ab34c8025c7f3806b. The test used the same pinned Qwen3-1.7B Q8_0 model as the larger comparison, with six generated emails, one VTT attachment and five authored questions. Expected answers were kept outside the imported directory.

| Case | Assistant review |
| --- | --- |
| Synthetic contact across two projects | Correct report/review connection, both emails cited. |
| Delivered transcript | Correct Friday, Gate C and 5-second cue, with a transcript citation. |
| Role mailbox | Admits no individual is named but calls the answer supported and assumes a person belongs to the named team. |
| Generic redactions | Falsely treats two REDACTED-NAME marks as one individual. |
| Exact calendar date | Correctly declines to invent a date; the response ends with an unfinished sentence. |

All five responses had valid answer objects and mechanically valid citations. The frozen pattern/status rubric passed **3/5** cases: both answerable questions and one of three unsupported questions. That is not an independent accuracy estimate. [The assistant review](ASSISTANT_REVIEW.json) is provisional and separate from the raw outputs.

The model made five calls, using **3,097 prompt tokens + 436 output tokens = 3,533 tokens**, and took **72.5 seconds** across the five question attempts. The separate startup preflight used 364 tokens. These are local CPU measurements; download/startup and indexing are excluded from question timing, and dollar cost is unknown. No real export or direct image/audio understanding was tested.

The identity index kept generic redactions separate. The incorrect same-person conclusion arose in the model's generated answer. Therefore index correctness and citation validity must not be presented as proof of semantic correctness. Retrieval is now the runner's default, and memory reuse/save remain explicit options.

Read [the standard-to-implementation notes](../../docs/LINDO_COMPATIBILITY.md), [the deterministic fixture check](../lindo/VALIDATION.json), [raw attempts with complete model/tool traces](attempts.json), and [metrics](metrics.json). Run python -m benchmarks.validate_lindo_agent to check unchanged model outputs, usage arithmetic and citations against the exact generated mail/VTT fixture. The ten focused adapter tests also cover scope isolation, ambiguous addresses, role mailboxes, date-policy invalidation, invalid cues, and topic retrieval beyond the first 40 contact messages.

Before using this for unattended work, evaluate a more capable answering agent and a claim-support review step on an approved actual delivery and separate held-out questions. Never promote a candidate memory note to a verified fact merely because its citation hash is valid.
