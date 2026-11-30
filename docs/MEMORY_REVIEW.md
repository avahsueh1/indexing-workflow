# Review candidate memory before reuse

Saved notes start pending. Ordinary search, the MCP find_memory tool, and the answering runner's memory mode return only approved, current notes. A rejected note is excluded even from experimental lookup. Approving a note records a reviewer's judgment; it does not certify truth or replace the original evidence.

The answering agent can propose notes but has no approval tool. The operator uses a separate CLI. Reviewer names and human/assistant labels are operator assertions, not authenticated identities. Someone with direct database or shell access can change the store; this is a workflow boundary, not an access-control system.

## Review a note

Run from the repository root, using the same store and collection as ingestion:

```sh
python -m indexing_workflow.mail_harness --store artifacts/lindo --scope delivery-a review-queue
python -m indexing_workflow.mail_harness --store artifacts/lindo --scope delivery-a review-open NOTE_ID
```

The second command returns the complete note, each exact cited excerpt, source metadata and a one-use review_token. Inspect whether every claim follows from those excerpts. Check identity scope, dates, later corrections, quoted copies, missing referents and media extraction uncertainty. A matching citation hash alone is insufficient. Use thread/open/attachment tools for more context when needed.

Write a decision JSON under ignored artifacts/, with exactly these fields:

```json
{
  "note_id": "NOTE_ID",
  "review_token": "TOKEN_FROM_REVIEW_OPEN",
  "decision": "approved",
  "reviewer": "Your reviewer name",
  "reviewer_kind": "human",
  "rationale": "Explain which source passages support the claims and any limits checked."
}
```

Use rejected if any claim lacks support. Set reviewer_kind to assistant for an assistant review; never label it independent human validation.

```sh
python -m indexing_workflow.mail_harness --store artifacts/lindo --scope delivery-a review-note artifacts/decision.json
python -m indexing_workflow.mail_harness.agent --store artifacts/lindo --scope delivery-a --mode memory --output artifacts/answer.json "Your question"
```

The runner always performs a bounded source search, then adds approved notes and opens any cited excerpt not already delivered by that search. A memory hit cannot suppress initial retrieval. MCP and model packets retain the approval decision, note and citations; detailed reviewer identities, timestamps and rationales remain in the operator audit. Resaving a note resets its review. A source change makes both old approvals and unfinished review tickets stale. Approval/rejection clears cached packets; the local audit table retains decision history. Reopen the note to reconsider a prior decision.

## Explicit experiments

The CLI's --allow-unreviewed-memory exposes pending notes as unverified hints. The lower-level memory command has --include-unreviewed. Neither includes rejected or stale notes. The original model benchmark explicitly opts into candidate memory to preserve its experimental condition. Do not report that condition as reviewed memory.

The larger-model repeat is frozen at its recorded commit. Its three original conditions isolate the larger model comparison as far as practical. A follow-up using reviewed notes must be reported separately, including the cold pass, review effort, reviewer type, and fallback searches. Human/host-assistant review tokens and labor are not measured by the local model's token counter.

The answering agent omits notes when all their supporting excerpts cannot be delivered within its bounded excerpt budget. Distinct slices of one source are combined without dropping previously visible text; this is a provenance check, not a guarantee that the note is true.
