"""Recompute agent metrics and verify source citations from saved artifacts only."""
import gzip
import json
from pathlib import Path
import sqlite3
from benchmarks.agent_eval import read,dump,evaluate_attempt,summarize
from indexing_workflow.mail_harness.mail import digest

class SavedSources:
    def __init__(self,root):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript("CREATE TABLE messages(id TEXT,mid TEXT); CREATE TABLE assets(id TEXT,mime TEXT);")
        self.units={u["id"]:u for u in read(root/"source_units.json")}
        self.messages={m["id"]:m for m in read(root/"source_manifest.json")}
        self.assets={a["id"]:a for a in read(root/"source_assets.json")}
        self.db.executemany("INSERT INTO messages VALUES (?,?)",[(m["id"],m["mid"]) for m in self.messages.values()])
        self.db.executemany("INSERT INTO assets VALUES (?,?)",[(a["id"],a["mime"]) for a in self.assets.values()])
        for unit in self.units.values():
            assert digest(unit["text"])==unit["sha"]
            loc=json.loads(unit["locator"])
            if loc["source"]=="decoded_email_body":
                body=self.messages[unit["message_id"]]["body"]
                assert body[loc["start"]:loc["end"]]==unit["text"]
                assert digest(body)==loc["source_body_sha256"]
            else:
                asset=self.assets[loc["asset_id"]]
                assert asset["sha"]==loc["asset_sha256"] and asset["message_id"]==unit["message_id"]
    def valid_citation(self,cite,scope):
        unit=self.units.get(cite.get("unit_id"))
        if not unit or unit["scope"]!=scope or unit["sha"]!=cite.get("unit_sha256"):
            return False
        a,b=cite.get("quote_start"),cite.get("quote_end")
        return isinstance(a,int) and isinstance(b,int) and 0<=a<b<=len(unit["text"]) and digest(unit["text"][a:b])==cite.get("quote_sha256")

def main():
    root=Path("reports/agent_eval")
    metrics=read(root/"metrics.json")
    cases=read("benchmarks/agent_eval_cases.json")["questions"]
    case_map={c["id"]:c for c in cases}
    store=SavedSources(root)
    with gzip.open(root/"traces.jsonl.gz","rt",encoding="utf-8") as handle:
        records=[json.loads(line) for line in handle]
    assert len(records)==metrics["attempts"]==metrics["questions"]*3
    assert len({(r["mode"],r["case_id"]) for r in records})==len(records)
    excerpts=0
    for r in records:
        assert r["question"]==case_map[r["case_id"]]["question"]
        assert r["model_calls"]==len(r["trace"])<=metrics["protocol"]["max_model_calls"]
        assert r["tool_calls"]==len(r["tools"])
        assert r["usage"]["prompt_tokens"]==sum(t["response"]["usage"]["prompt_tokens"] for t in r["trace"])
        assert r["usage"]["completion_tokens"]==sum(t["response"]["usage"]["completion_tokens"] for t in r["trace"])
        assert r["usage"]["cached_prompt_tokens"]==sum(t["response"]["usage"].get("prompt_tokens_details",{}).get("cached_tokens",0) for t in r["trace"])
        assert all(t["response"]["usage"]["prompt_tokens"]>0 for t in r["trace"])
        if r["answer"]:
            raw=json.loads(r["trace"][-1]["response"]["text"])
            for key in raw:
                assert raw[key]==r["answer"][key], "Final model answer was rewritten"
            assert r["answer"]["citations"]==[s["ref"] for s in r["answer"]["source_citations"]]
            for s in r["answer"]["source_citations"]:
                assert s["ref"] in r["visible_refs"] and store.valid_citation(s["citation"],"demo")
                unit=store.units[s["citation"]["unit_id"]]
                cite=s["citation"]
                assert s["text"]==unit["text"][cite["quote_start"]:cite["quote_end"]]
                assert s["locator"]==json.loads(unit["locator"])
                excerpts+=1
        assert evaluate_attempt(r,case_map[r["case_id"]],store)==r["evaluation"]
    assert summarize(records,cases)==metrics["summaries"]
    assert metrics["memory_after_update"]["active_notes"]==0
    assert metrics["memory_after_update"]["stale_notes"]>=metrics["memory_notes_created"]
    seed=read(root/"memory_seed.json")
    assert len(seed)==metrics["memory_notes_created"]
    for note in seed:
        matching=[r for r in records if r["mode"]=="retrieval" and r["question"]==note["question"] and r["answer"]]
        assert len(matching)==1
        answer=matching[0]["answer"]
        assert note["note"]==answer["memory_note"][:600]
        assert note["citations"]==[s["citation"] for s in answer["source_citations"][:4]]
    result={"status":"passed","answer_attempts":len(records),"model_calls":sum(r["model_calls"] for r in records),
            "cited_excerpts":excerpts,"memory_notes":len(seed),
            "checks":["raw final model output unchanged","actual per-call usage totals","citation hashes and source offsets",
                      "required citation groups and answer patterns","memory derived only from model output","stale notes after update"],
            "limits":"Automated matching does not establish general answer truth. Independent human review remains needed."}
    dump(root/"VALIDATION.json",result)
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()

