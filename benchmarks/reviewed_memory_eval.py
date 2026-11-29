"""Follow-up condition using explicitly reviewed notes from the frozen larger-model run."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from benchmarks.agent_eval import prepare_store, read, dump, evaluate_attempt, summarize
from benchmarks.stronger_agent_eval import save_records
from indexing_workflow.mail_harness.agent import ChatBackend, answer_question
from indexing_workflow.mail_harness.mail import digest
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import encode


def apply_reviews(store, notes, review_file):
    """Require a decision bound to each exact cold note and all its source quotes."""
    reviews = read(review_file)
    decisions = {r["question"]: r for r in reviews["decisions"]}
    if len(decisions) != len(reviews["decisions"]) or set(decisions) != {n["question"] for n in notes}:
        raise ValueError("Exactly one review decision per generated note is required")
    audit = []
    for note in notes:
        decision = decisions[note["question"]]
        text = note["question"] + "\n" + note["note"]
        if decision["note_sha256"] != digest(text) or decision["citations"] != note["citations"]:
            raise ValueError("Review does not match the exact cold-generated note and citations")
        saved = store.remember(text, note["citations"], "demo")
        reopened = store.note_for_review(saved["id"], "demo")
        result = store.review_note(saved["id"], decision["decision"], reviews["reviewer"], reviews["reviewer_kind"],
                                  decision["rationale"], reopened["review_token"], "demo")
        audit.append({"question": note["question"], "note": note["note"], "note_sha256": digest(text),
                      "sources": reopened["sources"], "result": result})
    return audit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", default="artifacts/reviewed-cold")
    p.add_argument("--reviews", default="benchmarks/stronger_memory_reviews.json")
    args = p.parse_args()
    root = Path("reports/reviewed_memory")
    root.mkdir(parents=True, exist_ok=True)
    cold = Path(args.cold)
    # The workflow downloads this exact generated-fixture artifact, never private mail.
    provenance = read(cold / "provenance.json")
    if provenance["source_commit"] != "35b90121bdc0361f339ddf536f63a2fe7fe327e3":
        raise ValueError("Unexpected cold-run source")
    if read(cold / "runtime.json")["model_sha256"] != read("benchmarks/stronger_agent_run.json")["model_sha256"]:
        raise ValueError("Cold and reviewed conditions must use identical model weights")
    notes = read(cold / "memory_seed.json")
    Path("artifacts").mkdir(exist_ok=True)
    store, setup = prepare_store(tempfile.mkdtemp(prefix="reviewed-memory-", dir="artifacts"))
    records = []
    try:
        audit = apply_reviews(store, notes, args.reviews)
        dump(root / "review_audit.json", audit)
        dump(root / "setup.json", setup)
        cases = read("benchmarks/agent_eval_cases.json")["questions"]
        backend = ChatBackend(timeout=1800)
        for case in cases:
            record = answer_question(store, "demo", case["question"], backend, "memory", 4)
            record["case_id"] = case["id"]
            record["condition"] = "reviewed_memory"
            record["evaluation"] = evaluate_attempt(record, case, store)
            initial = record["trace"][0]["messages"][1]["content"]
            record["initial_memory_notes"] = len(json.loads(initial.split("\nEvidence:\n", 1)[1]).get("notes", []))
            records.append(record)
            save_records(root, records)
            dump(root / "progress.json", {"completed": len(records), "expected": len(cases), "case": case["id"]})
            print(encode({"case": case["id"], "usage": record["usage"], "error": record["error"]}), flush=True)
        before = store.stats("demo")
        change = Path(tempfile.mkdtemp(prefix="reviewed-update-", dir="artifacts")) / "change.mail.json"
        dump(change, [{"id": "new", "subject": "PROJECT_42 new instruction",
                       "body_text": "Use the orange label now. This supersedes the green label."}])
        store.ingest(change, "demo", MediaConfig(enabled=False))
        after = store.stats("demo")
        assert after["active_notes"] == 0 and after["stale_notes"] >= len(notes)
        dump(root / "metrics.json", {"condition": "reviewed_memory", "attempts": len(records),
             "summary": summarize(records, cases)["memory"], "approved_notes": sum(a["result"]["review"]["decision"] == "approved" for a in audit),
             "rejected_notes": sum(a["result"]["review"]["decision"] == "rejected" for a in audit),
             "initial_memory_hits": sum(r["initial_memory_notes"] > 0 for r in records),
             "initial_retrieval_fallbacks": sum(r["initial_memory_notes"] == 0 for r in records),
             "memory_before_update": before, "memory_after_update": after,
             "source_commit": os.environ.get("GITHUB_SHA"), "cold_source_commit": provenance["source_commit"],
             "reviewer_kind": read(args.reviews)["reviewer_kind"], "review_cost_tokens": None, "review_cost_usd": None,
             "cost_usd": None, "paid_model_api_calls": 0,
             "limits": "Separate review-policy follow-up, not a model-only ablation. Review effort/tokens are unmetered; do not treat review as free or independent human ground truth."})
    finally:
        for filename, table, fields in [("source_manifest.json", "messages", ("id", "scope", "mid", "source_key", "body")),
                                         ("source_assets.json", "assets", ("id", "message_id", "scope", "mime", "name", "sha")),
                                         ("source_units.json", "units", ("id", "message_id", "scope", "kind", "text", "sha", "locator"))]:
            dump(root / filename, [{k: r[k] for k in fields} for r in store.db.execute("SELECT * FROM " + table)])
        store.close()


if __name__ == "__main__":
    main()
