"""Validate all five saved shards and aggregate without rewriting model answers."""
import gzip
import json
from pathlib import Path
from benchmarks.agent_eval import read, dump, evaluate_attempt, summarize
from benchmarks.validate_agent_eval import SavedSources


def main():
    root = Path("reports/stronger_agent")
    cases = read("benchmarks/agent_eval_cases.json")["questions"]
    case_map = {c["id"]: c for c in cases}
    records, runtimes, inventories = [], [], []
    # Public generated-fixture provenance was audited in the previous experiment.
    expected_bodies = sorted((m["source_key"], m["body"]) for m in read("reports/agent_eval/source_manifest.json") if m["mid"] != "new")
    expected_assets = sorted((a["sha"], a["name"], a["mime"]) for a in read("reports/agent_eval/source_assets.json"))
    expected_units = {(u["kind"], u["text"], u["sha"]) for u in read("reports/agent_eval/source_units.json")}
    excerpts = 0
    for shard in ["full-0", "full-1", "full-2", "full-3", "retrieval-memory"]:
        path = root / shard
        assert not (path / "failure.json").exists(), "An evaluation shard failed"
        metrics = read(path / "metrics.json")
        sources = SavedSources(path)
        inventories.append(sorted((m["source_key"], m["body"]) for m in sources.messages.values() if m["mid"] != "new"))
        assert inventories[-1] == expected_bodies, "Artifact differs from the committed generated source corpus"
        assert sorted((a["sha"], a["name"], a["mime"]) for a in sources.assets.values()) == expected_assets
        assert all((u["kind"], u["text"], u["sha"]) in expected_units for u in sources.units.values())
        runtimes.append(read(path / "runtime.json"))
        with gzip.open(path / "traces.jsonl.gz", "rt", encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle]
        assert len(rows) == metrics["attempts"]
        for r in rows:
            assert r["question"] == case_map[r["case_id"]]["question"]
            assert r["model_calls"] == len(r["trace"]) <= 4
            assert r["tool_calls"] == len(r["tools"])
            for field in ("prompt_tokens", "completion_tokens"):
                assert r["usage"][field] == sum(t["response"]["usage"][field] for t in r["trace"])
            if r["answer"]:
                raw = json.loads(r["trace"][-1]["response"]["text"])
                assert all(raw[k] == r["answer"][k] for k in raw)
                assert r["answer"]["citations"] == [s["ref"] for s in r["answer"]["source_citations"]]
                for s in r["answer"]["source_citations"]:
                    assert s["ref"] in r["visible_refs"] and sources.valid_citation(s["citation"], "demo")
                    unit = sources.units[s["citation"]["unit_id"]]
                    assert s["text"] == unit["text"][s["citation"]["quote_start"]:s["citation"]["quote_end"]]
                    assert s["locator"] == json.loads(unit["locator"])
                    excerpts += 1
            assert evaluate_attempt(r, case_map[r["case_id"]], sources) == r["evaluation"]
        assert summarize(rows, cases) == metrics["summaries"]
        assert metrics["memory_after_update"]["active_notes"] == 0
        assert metrics["memory_after_update"]["stale_notes"] >= metrics["memory_notes_created"]
        records.extend(rows)
    assert all(inventory == inventories[0] for inventory in inventories)
    cfg = read("benchmarks/stronger_agent_run.json")
    assert all(r["model_sha256"] == cfg["model_sha256"] and r["server_sha256"] == cfg["server_sha256"] for r in runtimes)
    assert {(r["mode"], r["case_id"]) for r in records} == {(mode, c["id"]) for mode in ("full_context", "retrieval", "memory") for c in cases}
    assert len(records) == len(cases) * 3
    notes = read(root / "retrieval-memory/memory_seed.json")
    for note in notes:
        matches = [r for r in records if r["mode"] == "retrieval" and r["question"] == note["question"] and r["answer"]]
        assert len(matches) == 1
        answer = matches[0]["answer"]
        assert note["note"] == answer["memory_note"][:600]
        assert note["citations"] == [s["citation"] for s in answer["source_citations"][:4]]
    result = {"protocol": cfg, "attempts": len(records), "summaries": summarize(records, cases),
              "model_calls": sum(r["model_calls"] for r in records), "cost_usd": None,
              "paid_model_api_calls": 0, "memory_notes_created": len(notes),
              "question_seconds_sum": sum(r["seconds"] for r in records),
              "limits": "Authored synthetic cases. Rubric passes are not independent answer accuracy. CPU cost unknown. Startup/preflight excluded from question totals. Shards overlap in wall time."}
    dump(root / "metrics.json", result)
    dump(root / "answers.json", [{k: v for k, v in r.items() if k not in {"trace", "tools"}} for r in records])
    dump(root / "VALIDATION.json", {"status": "passed", "attempts": len(records), "cited_excerpts": excerpts,
         "checks": ["all cases and conditions", "unchanged model outputs", "source citation hashes and offsets", "same source bodies", "model/server hashes", "usage and scoring recomputation", "memory provenance", "stale-note invalidation"],
         "limits": "Mechanical verification; does not establish semantic correctness."})
    dump(root / "PROVENANCE.json", {"status": "passed", "generated_messages_per_condition": len(expected_bodies),
         "asset_associations": len(expected_assets), "reference_source": "reports/agent_eval/PROVENANCE.json",
         "checks": ["message bodies equal the committed generated corpus", "media asset hashes equal generated slides/videos", "all indexed text equals previously recorded generated-fixture units"],
         "real_lindo_sample": False, "private_mail_used": False})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
