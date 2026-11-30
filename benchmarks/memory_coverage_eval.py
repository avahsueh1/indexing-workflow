"""Frozen before/after memory comparison on generated fixtures and new questions."""
import argparse
import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from benchmarks.agent_eval import prepare_store, read, dump, evaluate_attempt, summarize
from benchmarks.reviewed_memory_eval import apply_reviews
from benchmarks.stronger_agent_eval import save_records
from indexing_workflow.mail_harness.agent import ChatBackend, answer_question
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.mail import digest

BASELINE = "4b1737308343269b4475ce6aa84067d229133c40"
VARIANTS = ("retrieval", "previous_memory", "revised_memory")


def load_baseline(path):
    path = Path(path).resolve()
    actual = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    if actual != BASELINE:
        raise ValueError("Baseline checkout must be the frozen published version")
    for folder in ("data/mail_harness/pseudonym", "data/agent_eval", "reports/mail_harness"):
        for original in (path / folder).rglob("*"):
            if original.is_file():
                current = Path(original.relative_to(path))
                if not current.exists() or digest(current.read_bytes()) != digest(original.read_bytes()):
                    raise ValueError("Original fixture files differ from the frozen baseline: " + str(current))
    package = path / "indexing_workflow"
    spec = importlib.util.spec_from_file_location("_coverage_baseline", package / "__init__.py",
                                                 submodule_search_locations=[str(package)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return importlib.import_module("_coverage_baseline.mail_harness.agent")


def rebind_seed(store):
    """Fixture-only relocation: import-root-dependent IDs may differ by machine.

    Preserve note text, source identity, exact text hashes, offsets and review.
    This is not a product facility for transferring trust between collections.
    """
    cold = Path("reports/stronger_agent/retrieval-memory")
    old_messages = {m["id"]: m for m in read(cold / "source_manifest.json")}
    old_units = {u["id"]: u for u in read(cold / "source_units.json")}
    notes = read(cold / "memory_seed.json")
    reviews = read("benchmarks/stronger_memory_reviews.json")
    decisions = {d["question"]: d for d in reviews["decisions"]}
    bindings = []
    for note in notes:
        decision = decisions[note["question"]]
        assert decision["citations"] == note["citations"]
        assert decision["note_sha256"] == digest(note["question"] + "\n" + note["note"])
        mapped = []
        for cite in note["citations"]:
            old = old_units[cite["unit_id"]]
            message = old_messages[old["message_id"]]
            rows = store.db.execute("""SELECT units.* FROM units JOIN messages ON messages.id=units.message_id
                WHERE units.scope='demo' AND messages.source_key=? AND messages.mid=? AND messages.body=?
                AND units.kind=? AND units.sha=? AND units.text=?""",
                (message["source_key"], message["mid"], message["body"], old["kind"], old["sha"], old["text"])).fetchall()
            old_loc = json.loads(old["locator"])
            keys = ("source", "start", "end", "start_seconds", "end_seconds", "asset_sha256", "extraction", "recorded_unit_id")
            rows = [r for r in rows if all(json.loads(r["locator"]).get(k) == old_loc.get(k) for k in keys)]
            if len(rows) != 1:
                raise ValueError("Original seed evidence is missing or ambiguous")
            rebound = {**cite, "unit_id": rows[0]["id"]}
            if not store.valid_citation(rebound, "demo"):
                raise ValueError("Relocated seed quote failed its original hash/offset check")
            mapped.append(rebound)
            bindings.append({"original": cite, "current": rebound, "source_key": message["source_key"], "mid": message["mid"]})
        note["citations"] = mapped
        decision["citations"] = mapped
    return notes, reviews, bindings


def prepare(path):
    store, setup = prepare_store(path)
    store.ingest("data/memory_coverage/stress.mail.json", "demo", MediaConfig(enabled=False))
    # Review only the unchanged old seed; new question labels never create notes.
    notes, reviews, bindings = rebind_seed(store)
    review_path = Path(path) / "relocated_fixture_reviews.json"
    dump(review_path, reviews)
    audit = apply_reviews(store, notes, review_path)
    setup["stats"] = store.stats("demo")
    setup["seed_notes"] = len(notes)
    setup["fixture_citation_bindings"] = bindings
    return store, setup, audit


def export_sources(store, root):
    for filename, table, fields in [
        ("source_manifest.json", "messages", ("id", "scope", "mid", "source_key", "body")),
        ("source_assets.json", "assets", ("id", "message_id", "scope", "mime", "name", "sha")),
        ("source_units.json", "units", ("id", "message_id", "scope", "kind", "text", "sha", "locator"))]:
        dump(root / filename, [{k: row[k] for k in fields} for row in store.db.execute("SELECT * FROM " + table)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", type=int, required=True)
    parser.add_argument("--shards", type=int, default=6)
    parser.add_argument("--baseline", default="artifacts/coverage-baseline")
    args = parser.parse_args()
    if not 0 <= args.shard < args.shards:
        raise ValueError("Invalid shard")
    root = Path("reports/memory_coverage") / ("shard-" + str(args.shard))
    root.mkdir(parents=True, exist_ok=True)
    Path("artifacts").mkdir(exist_ok=True)
    baseline = load_baseline(args.baseline)
    store, setup, audit = prepare(tempfile.mkdtemp(prefix="coverage-", dir="artifacts"))
    records = []
    try:
        dump(root / "setup.json", setup)
        dump(root / "review_audit.json", audit)
        dump(root / "provenance.json", {
            "source_commit": os.environ.get("GITHUB_SHA"), "baseline_commit": BASELINE,
            "cases_sha256": digest(Path("benchmarks/memory_coverage_cases.json").read_bytes()),
            "stress_sha256": digest(Path("data/memory_coverage/stress.mail.json").read_bytes()),
            "input_status": "Generated fixtures only; no real Lindo mail; 20 new authored questions and one known regression.",
            "memory_seed": "Previous cold answers and their unchanged review decisions; no new answers saved."})
        cases = read("benchmarks/memory_coverage_cases.json")["questions"]
        backend = ChatBackend(timeout=600)
        for index, case in enumerate(cases):
            if index % args.shards != args.shard:
                continue
            # Rotate condition order by question; every condition for a question
            # uses the same runner, corpus, model, limits and existing notes.
            order = VARIANTS[index % 3:] + VARIANTS[:index % 3]
            for variant in order:
                function = baseline.answer_question if variant == "previous_memory" else answer_question
                mode = "retrieval" if variant == "retrieval" else "memory"
                record = function(store, "demo", case["question"], backend, mode, 4)
                record.update(case_id=case["id"], variant=variant, category=case["category"])
                record["evaluation"] = evaluate_attempt(record, case, store)
                records.append(record)
                save_records(root, records)
                dump(root / "progress.json", {"completed": len(records), "case": case["id"], "variant": variant})
                print(json.dumps({"case": case["id"], "variant": variant, "usage": record["usage"],
                                  "seconds": record["seconds"], "error": record["error"]}), flush=True)
        assert store.stats("demo")["active_notes"] == len(audit), "New evaluation answers must not create notes"
        dump(root / "metrics.json", {"attempts": len(records), "summaries": {
            variant: summarize([r for r in records if r["variant"] == variant], cases)["retrieval" if variant == "retrieval" else "memory"]
            for variant in VARIANTS}, "paid_model_api_calls": 0, "cost_usd": None,
            "limits": "Authored diagnostics; frozen notes; prompt/policy change, not an isolated component ablation; review labor unmetered."})
    except Exception as exc:
        dump(root / "failure.json", {"error_type": type(exc).__name__, "message": str(exc),
                                     "completed_attempts": len(records), "interrupted_call_usage": "unknown"})
        raise
    finally:
        export_sources(store, root)
        store.close()


if __name__ == "__main__":
    main()
