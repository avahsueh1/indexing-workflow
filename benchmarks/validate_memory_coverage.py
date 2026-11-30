"""Recompute the complete before/after run without rewriting any model answer."""
import hashlib
import argparse
import tempfile
import gzip
import json
from collections import Counter
from pathlib import Path
from benchmarks.agent_eval import read, dump, evaluate_attempt, summarize
from benchmarks.validate_agent_eval import SavedSources
from benchmarks.memory_coverage_eval import BASELINE, VARIANTS, prepare
from indexing_workflow.mail_harness.agent import answer_question
from indexing_workflow.mail_harness.mail import digest, split_body


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-current-prompts",action="store_true",help="Python 3.12: rebuild initial prompts without model calls")
    args=parser.parse_args()
    root = Path("reports/memory_coverage")
    cases = read("benchmarks/memory_coverage_cases.json")["questions"]
    case_map = {c["id"]: c for c in cases}
    assert len(case_map) == len(cases) == 21
    original = read("reports/stronger_agent/retrieval-memory/source_manifest.json")
    expected_bodies = [(m["source_key"], m["body"]) for m in original if m["mid"] != "new"]
    stress = read("data/memory_coverage/stress.mail.json")
    expected_bodies += [("stress.mail.json#" + m["id"], m["body_text"]) for m in stress]
    expected_assets = sorted((a["sha"], a["name"], a["mime"]) for a in read("reports/agent_eval/source_assets.json"))
    allowed_units = {(u["kind"], u["text"], u["sha"]) for u in read("reports/stronger_agent/retrieval-memory/source_units.json")}
    allowed_units |= {(part["kind"], part["text"], digest(part["text"])) for m in stress for part in split_body(m["body_text"])}
    notes = read("reports/stronger_agent/retrieval-memory/memory_seed.json")
    decisions = {d["question"]: d for d in read("benchmarks/stronger_memory_reviews.json")["decisions"]}
    approved = {n["question"] + "\n" + n["note"] for n in notes if decisions[n["question"]]["decision"] == "approved"}
    cfg = read("benchmarks/stronger_agent_run.json")
    records, commits, excerpts = [], set(), 0
    for shard in range(6):
        path = root / ("shard-" + str(shard))
        assert not (path / "failure.json").exists(), "Retained failed shard is not a complete comparison"
        sources = SavedSources(path)
        assert sorted((m["source_key"], m["body"]) for m in sources.messages.values()) == sorted(expected_bodies)
        assert sorted((a["sha"], a["name"], a["mime"]) for a in sources.assets.values()) == expected_assets
        assert all((u["kind"], u["text"], u["sha"]) in allowed_units for u in sources.units.values())
        assert len(sources.messages) == 82 and len(sources.units) == 105
        provenance = read(path / "provenance.json")
        assert provenance["baseline_commit"] == BASELINE
        assert provenance["cases_sha256"] == digest(Path("benchmarks/memory_coverage_cases.json").read_bytes())
        assert provenance["stress_sha256"] == digest(Path("data/memory_coverage/stress.mail.json").read_bytes())
        commits.add(provenance["source_commit"])
        runtime = read(path / "runtime.json")
        assert runtime["model_sha256"] == cfg["model_sha256"] and runtime["server_sha256"] == cfg["server_sha256"]
        audits = read(path / "review_audit.json")
        assert len(audits) == len(notes)
        for audit, note in zip(audits, notes):
            assert audit["question"] == note["question"] and audit["note"] == note["note"]
            assert audit["note_sha256"] == digest(note["question"] + "\n" + note["note"])
            assert audit["result"]["review"]["decision"] == decisions[note["question"]]["decision"]
            assert audit["result"]["review"]["rationale"] == decisions[note["question"]]["rationale"]
            for source, old_cite in zip(audit["sources"], note["citations"]):
                cite = source["citation"]
                assert sources.valid_citation(cite, "demo")
                assert all(cite[k] == old_cite[k] for k in ("unit_sha256", "quote_sha256", "quote_start", "quote_end"))
                assert source["text"] == sources.units[cite["unit_id"]]["text"][cite["quote_start"]:cite["quote_end"]]
        with gzip.open(path / "traces.jsonl.gz", "rt", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle]
        metrics = read(path / "metrics.json")
        assert len(rows) == metrics["attempts"]
        for r in rows:
            assert r["variant"] in VARIANTS and r["question"] == case_map[r["case_id"]]["question"]
            assert r["model_calls"] == len(r["trace"]) <= 4 and r["tool_calls"] == len(r["tools"])
            assert r["mode"] == ("retrieval" if r["variant"] == "retrieval" else "memory")
            for field in ("prompt_tokens", "completion_tokens"):
                assert r["usage"][field] == sum(t["response"]["usage"][field] for t in r["trace"])
            initial = json.loads(r["trace"][0]["messages"][1]["content"].split("\nEvidence:\n", 1)[1])
            if r["variant"] == "revised_memory":
                assert "source_search" in initial and r["tools"][0]["name"] == "search_evidence"
                assert r["memory_context_policy"] == "source_search_plus_compact_notes_v1"
            for event in r["tools"]:
                payload = event["response"]
                for note in payload.get("notes", payload.get("memory_notes", [])):
                    assert note["note"] in approved and note["review"]["decision"] == "approved"
                    if r["variant"] != "previous_memory":
                        assert set(note["review"]) == {"decision"}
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
        for variant in VARIANTS:
            mode = "retrieval" if variant == "retrieval" else "memory"
            assert summarize([r for r in rows if r["variant"] == variant], cases)[mode] == metrics["summaries"][variant]
        records.extend(rows)
    assert len(commits) == 1 and None not in commits
    assert Counter((r["variant"], r["case_id"]) for r in records) == Counter((v, c["id"]) for v in VARIANTS for c in cases)
    if args.check_current_prompts:
        class NoModel:
            def complete(self,messages,max_tokens=384):
                return {"text":json.dumps({"action":"answer","status":"unsupported",
                    "answer":"Prompt check only.","citations":[],"memory_note":""}),
                    "usage":{"prompt_tokens":0,"completion_tokens":0},"seconds":0,
                    "estimated_api_cost_usd":None,"finish_reason":"stop","model":"no-model-prompt-check"}
        with tempfile.TemporaryDirectory(prefix="coverage-prompt-check-") as directory:
            current,_,_=prepare(directory)
            try:
                for saved in records:
                    if saved["variant"]=="revised_memory":
                        check=answer_question(current,"demo",saved["question"],NoModel(),"memory",4)
                        assert check["trace"][0]["messages"]==saved["trace"][0]["messages"], "Current initial prompt differs: "+saved["case_id"]
            finally:
                current.close()
        print("Current revised initial prompts match all 21 frozen requests; no model called.")
    result = {"attempts": len(records), "questions": len(cases), "new_questions": 20, "known_regressions": 1,
              "source_commit": next(iter(commits)), "baseline_commit": BASELINE, "summaries": {}, "new_question_summaries": {},
              "paid_model_api_calls": 0, "cost_usd": None, "review_cost_tokens": None,
              "limits": "Automatic checks are not semantic accuracy. New authored diagnostics, not independent human ground truth. Prompt, memory admission and retrieval policy differ; no component-only causal claim."}
    for variant in VARIANTS:
        mode = "retrieval" if variant == "retrieval" else "memory"
        result["summaries"][variant] = summarize([r for r in records if r["variant"] == variant], cases)[mode]
        result["new_question_summaries"][variant] = summarize([r for r in records if r["variant"] == variant and r["category"] != "known_regression"], cases)[mode]
    dump(root / "metrics.json", result)
    dump(root / "answers.json", [{k: v for k, v in r.items() if k not in {"trace", "tools"}} for r in records])
    review_path=root / "ANSWER_REVIEW.json"
    if review_path.exists():
        review=read(review_path)
        answer_bytes=(root / "answers.json").read_bytes()
        blob=hashlib.sha1(b"blob "+str(len(answer_bytes)).encode()+b"\0"+answer_bytes).hexdigest()
        assert review["answers_git_blob"]==blob
        assert review["reviewer_kind"]=="assistant" and review["independent"] is False
        indexed={(r["case_id"],r["variant"]):r for r in records}
        decisions=review["decisions"]
        assert Counter((d["case_id"],d["variant"]) for d in decisions)==Counter(indexed.keys())
        for d in decisions:
            saved=indexed[d["case_id"],d["variant"]]
            assert d["question"]==saved["question"] and d["category"]==saved["category"]
            assert d["answer"]==saved["answer"]["answer"] and d["model_status"]==saved["answer"]["status"]
            assert d["cited_refs"]==saved["answer"]["citations"] and d["automatic_pass"]==saved["evaluation"]["automatic_pass"]
            assert d["content"] in {"correct","partial","incorrect","appropriate_uncertainty"}
            assert d["citations"] in {"complete","incomplete","irrelevant"} and d["rationale"].strip()
            assert d["strict_review_pass"]==(d["content"] in {"correct","appropriate_uncertainty"} and d["citations"]=="complete")
        for variant in VARIANTS:
            selected=[d for d in decisions if d["variant"]==variant]
            fresh=[d for d in selected if d["category"]!="known_regression"]
            assert review["summary"][variant]=={
                "new_strict_review_pass":sum(d["strict_review_pass"] for d in fresh),"new_questions":len(fresh),
                "all_strict_review_pass":sum(d["strict_review_pass"] for d in selected),"all_questions":len(selected)}
    dump(root / "VALIDATION.json", {"status": "passed", "attempts": len(records), "cited_excerpts": excerpts,
        "checks": ["all cases and three conditions", "frozen note texts, reviews and quote hashes", "generated corpus provenance", "model/server hashes", "unchanged answers", "citation integrity", "usage and grading recomputation", "revised memory always searches", "compact review metadata"],
        "limits": "Mechanical validation does not prove semantic correctness or coverage of every question part."})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
