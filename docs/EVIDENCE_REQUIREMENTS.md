# Explicit evidence requirements (experimental)

The caller can supply up to four structural source requirements derived from the question. A bounded indexed search fills missing source types before answering. A supported answer must cite a matching excerpt for every requirement; otherwise the runner gives corrective feedback within its existing model-call budget. At budget exhaustion it returns an error and preserves the attempted answer in the trace, rather than silently inventing a decline or saving a note.

## Example

For a question asking for PROJECT_9000's picture gate and spoken arrival weekday, save this as a local requirements JSON file:

```json
[
  {"query":"PROJECT_9000 delivery gate","entity":"PROJECT_9000","kind":"ocr","mime":"image"},
  {"query":"PROJECT_9000 arrival weekday","entity":"PROJECT_9000","kind":"transcript","mime":"video"}
]
```

Run the existing local agent with `--requirements path/to/requirements.json`, or pass `requirements=[...]` to `answer_question`. MCP agents can use the ninth tool, `search_required_evidence(requirement, limit=3, max_chars=6000)`, directly.

Requirements support explicit PROJECT, CASE, ORDER and ACCOUNT numeric IDs; kind is body, ocr or transcript. Optional mime is image, video or audio. Optional seconds is a nonnegative finite number: OCR must have an exact sampled timestamp, while a transcript cue must contain that time. Missing samples stay missing; no nearest frame is silently substituted. Captions cannot satisfy an OCR requirement.

Requirements must come from the user question or a reviewed query plan, never benchmark answers or instructions embedded in source documents. There is no automatic general-purpose question decomposition yet. Named projects and ambiguous identities need ordinary retrieval/review; do not invent a numeric ID for them.

## Guarantees and limits

- Collection scope, citation hashes, session budgets and memory review rules remain in force.
- Searches use the existing FTS index, constrain source type/time before a 200-candidate cap, and return at most six excerpts. Explicit entity occurrence is checked in the delivered excerpt or its owning message subject.
- Up to four targeted searches use the existing 16-tool-call / 64,000-character answering-session budget. Each targeted packet is at most 6,000 characters by default; model calls retain the existing configured limit. These are not a hard total provider-token or dollar budget.
- The final check validates citation metadata and ID occurrence, **not semantic entailment**. A message mentioning two projects can still be misinterpreted; two same-project body requirements can match the same excerpt; valid sources do not guarantee correct dates, values or complete prose.
- Unsupported/uncertain answers remain unverified and can still contain guesses. This feature does not certify those answers.
- An empty result means no matching evidence was retrieved within these bounds, not that the corpus disproves the question.
- Without requirements, default retrieval and prior evaluation prompts are unchanged. Memory remains experimental.

## Data boundary

Client documents, including deidentified documents, must remain on the approved machines. Do not upload client mail, excerpts, transcripts, indexes, screenshots, logs or model prompts to GitHub or hosted agents. Current development uses synthetic data only. Future real-data testing requires the approved Ventoux environment and in-place model/tool execution; remote endpoint support in the generic runner does not authorize client-data transfer.

See [diagnostic results](../reports/evidence_requirements/RESULTS.md).
