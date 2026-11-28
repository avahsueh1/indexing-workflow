# Event extraction spot-check

Before examining neural retrieval scores, the assistant read the first eight news event records ordered by stable event ID, using the corrected graph and original paragraph boundaries. This is a small development diagnostic, not an independent accuracy estimate. The later 25-path audit concerns returned connections, a different unit of evaluation.

| Event ID | Source span | Observation |
|---|---|---|
| `002e0362a65625a24182` | `mhr-0603`, 5247–5567 | “Acquire” concerns obtaining health information, not a company acquisition. The STI acronym is merely co-mentioned. |
| `0038b790d2e8c115a667` | `mhr-0064`, 9166–9313 | “Launch” describes a cricket shot. The action label needs domain context before it can describe a business/product event. |
| `0051c5b19f97adec7023` | `mhr-0328`, 1387–1590 | A reporting controversy is present, but the captured entities are not necessarily the reporter or grammatical agent. |
| `0082ff6ca84ebff9600a` | `mhr-0448`, 1131–1298 | “Report” is a noun naming a document, not an assertion that an organization performed an event in this sentence. |
| `0090696c6cfae0c218c4` | `mhr-0397`, 1642–1723 | A historical company launch is described. The bare year 2000 is not captured by the limited date-mention regex. Publication date remains separate. |
| `00a40a87d515130cc99d` | `mhr-0072`, 12732–12801 | A scheduled future launch is present. The modal-pattern flag misses “scheduled”; the abbreviated month is not resolved into an event date. |
| `00d0321fee140df41908` | `mhr-0029`, 4191–4325 | “Report” refers to documents and a prediction. Co-mentioning the US does not identify a specific government reporting event. |
| `00f9f93f1c17bb9404e2` | `mhr-0049`, 26602–26660 | The name heuristic captures “Announced March” and sentence splitting stops at a decimal point. This is a malformed entity and an incomplete sentence. |

All eight quotes match their stored source offsets mechanically. That does not make their event interpretations reliable. The candidate representation deliberately does not assign subject/object roles, equate events, or assert causality. A false negation/modal flag means no configured pattern was detected, not that a statement is definitely affirmative or certain.

These findings support treating story bundles as inspection aids. A next extractor should use contextual entity typing, robust sentence segmentation, semantic argument roles, temporal normalization, and explicit unknown states. It should be evaluated against separately annotated event mentions and relations. Fixing the nine known entity-label cases does not solve these broader extraction problems.
