"""Recheck saved model outputs against the exact generated Lindo fixture."""
import json
from pathlib import Path
import re
import sqlite3
from benchmarks.agent_eval import read,dump,evaluate_attempt
from benchmarks.lindo_agent_eval import CASES
from indexing_workflow.mail_harness.mail import digest,load_messages
from indexing_workflow.mail_harness.transcripts import parse
from indexing_workflow.mail_harness.store import encode

class FixtureSources:
    def __init__(self,root):
        parsed={m.message_id:m for m in load_messages(Path("data/lindo_demo/messages.mail.json"),Path("data/lindo_demo"))}
        self.messages={m["id"]:m for m in read(root/"source_manifest.json")}
        assert {m["mid"] for m in self.messages.values()}==set(parsed)
        self.assets={}
        self.checked=set()
        self.db=sqlite3.connect(":memory:")
        self.db.executescript("CREATE TABLE messages(id TEXT,mid TEXT); CREATE TABLE assets(id TEXT,mime TEXT);")
        for mid,m in self.messages.items():
            source=parsed[m["mid"]]
            assert m["body"]==source.body and json.loads(m["headers"])==source.headers and m["source_key"]==source.key
            self.db.execute("INSERT INTO messages VALUES (?,?)",(mid,m["mid"]))
            for i,asset in enumerate(source.assets):
                aid=digest(mid+"|"+str(i)+"|"+asset.name)[:24]
                self.assets[aid]=(mid,asset)
                self.db.execute("INSERT INTO assets VALUES (?,?)",(aid,asset.mime))
    def check(self,s):
        m=self.messages[s["message_id"]]
        loc,cite=s["locator"],s["citation"]
        if loc["source"]=="decoded_email_body":
            assert digest(m["body"])==loc["source_body_sha256"]
            unit=m["body"][loc["start"]:loc["end"]]
            assert s["kind"]=="body" and loc["start"]==0 and loc["end"]==len(m["body"])
            expected=digest(s["message_id"]+"|None|body|0:0|"+digest(unit))[:32]
        else:
            mid,asset=self.assets[loc["asset_id"]]
            assert mid==s["message_id"] and digest(asset.data)==loc["asset_sha256"]
            cues=parse(asset.data.decode("utf-8-sig"))
            cue=next(c for c in cues if c["start_seconds"]==loc["start_seconds"] and c["end_seconds"]==loc["end_seconds"])
            assert loc["extraction"]=="delivered_transcript" and s["kind"]=="transcript"
            assert digest(cue["text"])==loc["segment_text_sha256"]
            unit=cue["text"][loc["segment_start"]:loc["segment_end"]]
            expected=digest(s["message_id"]+"|"+loc["asset_id"]+"|transcript|0:0|"+digest(unit))[:32]
        assert cite["unit_id"]==expected and digest(unit)==cite["unit_sha256"]
        a,b=cite["quote_start"],cite["quote_end"]
        assert 0<=a<b<=len(unit) and unit[a:b]==s["text"] and digest(s["text"])==cite["quote_sha256"]
        self.checked.add(encode(cite))
    def valid_citation(self,cite,scope):
        return scope=="demo" and encode(cite) in self.checked

def main():
    root=Path("reports/lindo_agent")
    records=read(root/"attempts.json")
    metrics=read(root/"metrics.json")
    cases={c["id"]:c for c in CASES}
    assert read(root/"cases.json")==CASES
    assert len(records)==len(cases)==metrics["cases"]
    assert {r["case_id"] for r in records}==set(cases)
    sources=FixtureSources(root)
    checked=0
    for r in records:
        assert r["question"]==cases[r["case_id"]]["question"]
        assert r["model_calls"]==len(r["trace"])<=4 and r["tool_calls"]==len(r["tools"])
        for field in ("prompt_tokens","completion_tokens"):
            assert r["usage"][field]==sum(t["response"]["usage"][field] for t in r["trace"])
        if r["answer"]:
            raw=json.loads(r["trace"][-1]["response"]["text"])
            assert all(raw[k]==r["answer"][k] for k in raw)
            assert r["answer"]["citations"]==[s["ref"] for s in r["answer"]["source_citations"]]
            for s in r["answer"]["source_citations"]:
                assert s["ref"] in r["visible_refs"]
                sources.check(s)
                checked+=1
        assert evaluate_attempt(r,cases[r["case_id"]],sources)==r["evaluation"]
    assert metrics["valid_answers"]==sum(bool(r["answer"]) for r in records)
    assert metrics["automatic_pass"]==sum(r["evaluation"]["automatic_pass"] for r in records)
    assert metrics["model_calls"]==sum(r["model_calls"] for r in records)
    for field in ("prompt_tokens","completion_tokens"):
        assert metrics[field]==sum(r["usage"][field] for r in records)
    assert metrics["seconds"]==sum(r["seconds"] for r in records)
    assert metrics["citation_integrity"] is True
    result={"status":"passed","attempts":len(records),"cited_excerpts":checked,
        "checks":["unchanged model final outputs","usage arithmetic","original generated mail headers/bodies",
                  "source unit/quote hashes","original VTT bytes and cue times","automatic grading recomputation"],
        "limits":"These checks establish provenance and arithmetic, not semantic correctness."}
    dump(root/"VALIDATION.json",result)
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
