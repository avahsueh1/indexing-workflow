"""Recompute the reviewed-memory condition and verify approval/source provenance."""
import gzip
import json
from pathlib import Path
from benchmarks.agent_eval import read, dump, evaluate_attempt, summarize
from benchmarks.validate_agent_eval import SavedSources
from indexing_workflow.mail_harness.mail import digest


def main():
    root = Path("reports/reviewed_memory")
    sources = SavedSources(root)
    metrics = read(root / "metrics.json")
    reviews = read("benchmarks/stronger_memory_reviews.json")
    decisions = {r["question"]: r for r in reviews["decisions"]}
    cold = read("reports/stronger_agent/retrieval-memory/memory_seed.json")
    assert set(decisions) == {n["question"] for n in cold}
    audits = read(root / "review_audit.json")
    assert len(audits) == len(cold)
    approved = set()
    for audit, note in zip(audits, cold):
        decision = decisions[note["question"]]
        text = note["question"] + "\n" + note["note"]
        assert audit["question"] == note["question"] and audit["note"] == note["note"]
        assert audit["note_sha256"] == decision["note_sha256"] == digest(text)
        assert decision["citations"] == note["citations"] == [s["citation"] for s in audit["sources"]]
        review = audit["result"]["review"]
        assert review["decision"] == decision["decision"] and review["rationale"] == decision["rationale"]
        assert review["reviewer"] == reviews["reviewer"] and review["reviewer_kind"] == reviews["reviewer_kind"]
        for source in audit["sources"]:
            cite = source["citation"]
            assert sources.valid_citation(cite, "demo")
            assert source["text"] == sources.units[cite["unit_id"]]["text"][cite["quote_start"]:cite["quote_end"]]
        if decision["decision"] == "approved":
            approved.add(text)
    cases = read("benchmarks/agent_eval_cases.json")["questions"]
    case_map = {c["id"]: c for c in cases}
    with gzip.open(root / "traces.jsonl.gz", "rt", encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle]
    assert len(records) == len(cases) == metrics["attempts"]
    assert {r["case_id"] for r in records} == set(case_map)
    excerpts = 0
    for r in records:
        assert r["condition"] == "reviewed_memory" and r["memory_policy"] == "approved_only"
        assert r["question"] == case_map[r["case_id"]]["question"]
        assert r["model_calls"] == len(r["trace"]) <= 4 and r["tool_calls"] == len(r["tools"])
        for field in ("prompt_tokens", "completion_tokens"):
            assert r["usage"][field] == sum(t["response"]["usage"][field] for t in r["trace"])
        initial = json.loads(r["trace"][0]["messages"][1]["content"].split("\nEvidence:\n", 1)[1])
        assert r["initial_memory_notes"] == len(initial.get("notes", []))
        for tool in r["tools"]:
            for note in tool["response"].get("notes", tool["response"].get("memory_notes", [])):
                assert note["note"] in approved and note["status"] == "reviewed_note"
                assert note["review"]["decision"] == "approved"
        if r["answer"]:
            raw = json.loads(r["trace"][-1]["response"]["text"])
            assert all(raw[k] == r["answer"][k] for k in raw)
            assert r["answer"]["citations"] == [s["ref"] for s in r["answer"]["source_citations"]]
            for source in r["answer"]["source_citations"]:
                cite = source["citation"]
                assert source["ref"] in r["visible_refs"] and sources.valid_citation(cite, "demo")
                assert source["text"] == sources.units[cite["unit_id"]]["text"][cite["quote_start"]:cite["quote_end"]]
                assert source["locator"] == json.loads(sources.units[cite["unit_id"]]["locator"])
                excerpts += 1
        assert evaluate_attempt(r, case_map[r["case_id"]], sources) == r["evaluation"]
    assert summarize(records, cases)["memory"] == metrics["summary"]
    assert metrics["approved_notes"] == len(approved)
    assert metrics["rejected_notes"] == len(audits) - len(approved)
    assert metrics["initial_memory_hits"] == sum(r["initial_memory_notes"] > 0 for r in records)
    assert metrics["initial_retrieval_fallbacks"] == len(records) - metrics["initial_memory_hits"]
    assert metrics["memory_after_update"]["active_notes"] == 0
    cfg = read("benchmarks/stronger_agent_run.json")
    runtime = read(root / "runtime.json")
    assert runtime["model_sha256"] == cfg["model_sha256"] and runtime["server_sha256"] == cfg["server_sha256"]
    result = {"status": "passed", "attempts": len(records), "cited_excerpts": excerpts,
              "approved_notes": len(approved), "rejected_notes": len(audits) - len(approved),
              "checks": ["exact cold note and citation binding", "reopened review evidence", "approved notes only", "raw answer preservation", "citation hashes", "usage and grading recomputation", "stale-note invalidation", "runtime hashes"],
              "limits": "Approval reflects a recorded reviewer judgment, not guaranteed truth or independent human validation."}
    dump(root / "VALIDATION.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
