"""Frozen synthetic-fixture comparison; never accepts a private input directory."""
import argparse
import gzip
import json
import os
from pathlib import Path
import tempfile
import time
from benchmarks.agent_eval import prepare_store, read, dump, evaluate_attempt, summarize
from indexing_workflow.mail_harness.agent import ChatBackend, answer_question
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import encode


def save_records(root, records):
    with gzip.open(root / "traces.jsonl.gz", "wt", encoding="utf-8") as handle:
        for row in records:
            handle.write(encode(row) + "\n")
    dump(root / "answers.json", [{k: v for k, v in r.items() if k not in {"trace", "tools"}} for r in records])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", choices=["full-0", "full-1", "full-2", "full-3", "retrieval-memory"], required=True)
    args = parser.parse_args()
    root = Path("reports/stronger_agent") / args.shard
    root.mkdir(parents=True, exist_ok=True)
    Path("artifacts").mkdir(exist_ok=True)
    store, setup = prepare_store(tempfile.mkdtemp(prefix="stronger-", dir="artifacts"))
    backend = ChatBackend(timeout=1800)
    cases = read("benchmarks/agent_eval_cases.json")["questions"]
    records, notes = [], []
    started = time.perf_counter()
    dump(root / "setup.json", setup)
    dump(root / "provenance.json", {"source_commit": os.environ.get("GITHUB_SHA"),
         "inputs": ["data/mail_harness/pseudonym", "data/agent_eval"],
         "data_status": "Generated emails, Pillow slides, espeak-ng narration; no real user mail",
         "prior_extraction_commit": "40207395a8942274673e1e4291bb69eb70bbc5f7"})
    try:
        if args.shard.startswith("full-"):
            selected = [c for i, c in enumerate(cases) if i % 4 == int(args.shard[-1])]
            stages = [("full_context", selected)]
        else:
            stages = [("retrieval", cases), ("memory", cases)]
        for mode, selected in stages:
            if mode == "memory":
                for note in notes:
                    store.remember(note["question"] + "\n" + note["note"], note["citations"], "demo")
                dump(root / "memory_seed.json", notes)
            for case in selected:
                record = answer_question(store, "demo", case["question"], backend, mode, 4, allow_unreviewed_memory=True)
                record["case_id"] = case["id"]
                record["evaluation"] = evaluate_attempt(record, case, store)
                records.append(record)
                if mode == "retrieval" and record["answer"]:
                    answer = record["answer"]
                    if answer.get("memory_note", "").strip() and answer["source_citations"]:
                        notes.append({"question": case["question"], "note": answer["memory_note"][:600],
                                      "citations": [s["citation"] for s in answer["source_citations"][:4]]})
                save_records(root, records)
                dump(root / "progress.json", {"completed": len(records), "case": case["id"], "mode": mode})
                print(encode({"case": case["id"], "mode": mode, "usage": record["usage"],
                              "seconds": record["seconds"], "error": record["error"]}), flush=True)
        before = store.stats("demo")
        update = Path(tempfile.mkdtemp(prefix="stronger-update-", dir="artifacts")) / "change.mail.json"
        dump(update, [{"id": "new", "subject": "PROJECT_42 new instruction",
                       "body_text": "Use the orange label now. This supersedes the green label."}])
        store.ingest(update, "demo", MediaConfig(enabled=False))
        after = store.stats("demo")
        assert after["active_notes"] == 0 and after["stale_notes"] >= len(notes)
        dump(root / "metrics.json", {"shard": args.shard, "attempts": len(records),
             "summaries": summarize(records, cases), "elapsed_seconds": time.perf_counter() - started,
             "memory_notes_created": len(notes), "memory_before_update": before, "memory_after_update": after,
             "cost_usd": None, "paid_model_api_calls": 0})
    except Exception as exc:
        dump(root / "failure.json", {"error_type": type(exc).__name__, "message": str(exc),
             "completed_attempts": len(records), "interrupted_call_usage": "unknown"})
        raise
    finally:
        dump(root / "source_manifest.json", [{k: r[k] for k in ("id", "scope", "mid", "source_key", "body")} for r in store.db.execute("SELECT * FROM messages")])
        dump(root / "source_assets.json", [{k: r[k] for k in ("id", "message_id", "scope", "mime", "name", "sha")} for r in store.db.execute("SELECT * FROM assets")])
        dump(root / "source_units.json", [{k: r[k] for k in ("id", "message_id", "scope", "kind", "text", "sha", "locator")} for r in store.db.execute("SELECT * FROM units")])
        store.close()


if __name__ == "__main__":
    main()
