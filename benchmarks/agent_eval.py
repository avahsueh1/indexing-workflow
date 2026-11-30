"""Run a real answering model against full context, retrieval, and cited memory."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sqlite3
import statistics
import tempfile
import time
from urllib.parse import urlparse
from indexing_workflow.mail_harness.agent import ChatBackend,answer_question
from indexing_workflow.mail_harness.mail import digest
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore,encode

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def dump(path,value):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def prepare_store(path):
    """Reuse recorded REAL extraction output, verifying its source bytes/association.

    This avoids measuring OCR/model installation again in an answering experiment.
    It is only a fixture adapter; ordinary users ingest their own files normally.
    """
    store=EvidenceStore(path)
    store.ingest("data/mail_harness/pseudonym","demo",MediaConfig(enabled=False))
    store.ingest("data/agent_eval","demo",MediaConfig(enabled=False))
    messages={m["id"]:m for m in read("reports/mail_harness/message_manifest.json") if m["scope"]=="pseudonym"}
    old_assets={a["id"]:a for a in read("reports/mail_harness/attachments.json") if a["scope"]=="pseudonym"}
    current={r["source_key"]:r["id"] for r in store.db.execute("SELECT source_key,id FROM messages WHERE scope='demo'")}
    imported=0
    with store.db:
        for unit in read("reports/mail_harness/extracted_units.json"):
            if unit["scope"]!="pseudonym":
                continue
            loc=json.loads(unit["locator"])
            if loc["source"]!="attachment_extraction":
                continue
            assert digest(unit["text"])==unit["sha"]
            old=old_assets[loc["asset_id"]]
            message=messages[unit["message_id"]]
            mid=current[message["source_key"]]
            asset=store.db.execute("SELECT * FROM assets WHERE message_id=? AND sha=? AND name=?",(mid,old["sha256"],old["name"])).fetchone()
            assert asset and digest(Path(asset["path"]).read_bytes())==old["sha256"]
            result=json.loads(asset["result"])
            result.update(status="recorded_extraction_reused",errors=[],
                          coverage=old["coverage"],frames=[])
            store.db.execute("UPDATE assets SET result=? WHERE id=?",(encode(result),asset["id"]))
            loc.update(asset_id=asset["id"],recorded_unit_id=unit["id"],
                       recorded_source_commit="40207395a8942274673e1e4291bb69eb70bbc5f7")
            loc.pop("frame_path",None) # The original is available; old CI cache paths are not.
            store._unit(mid,"demo",unit["kind"],unit["text"],loc,True,asset["id"],"recorded:"+unit["id"])
            imported+=1
        store._bump("demo")
    return store,{"reused_extraction_units":imported,"stats":store.stats("demo"),
                  "source":"Previously measured real OCR/ASR outputs, source byte hashes checked; no new extraction run"}

def evaluate_attempt(record,case,store):
    answer=record.get("answer")
    correct_format=bool(answer and answer.get("answer","").strip())
    supported=bool(answer and answer.get("status")=="supported")
    pattern_match=bool(correct_format and all(re.search(p,answer["answer"],re.I|re.S) for p in case.get("patterns",[])))
    decision_correct=(supported if case["answerable"] else bool(correct_format and answer["status"] in {"unsupported","uncertain"}))
    sources=answer.get("source_citations",[]) if answer else []
    def match(source,group):
        msg=store.db.execute("SELECT mid FROM messages WHERE id=?",(source["message_id"],)).fetchone()
        if group.get("mid") and msg[0]!=group["mid"]:
            return False
        if group.get("mids") and msg[0] not in group["mids"]:
            return False
        if group.get("kind") and source["kind"]!=group["kind"]:
            return False
        if group.get("text") and group["text"].lower() not in source["text"].lower():
            return False
        loc=source["locator"]
        if "min_seconds" in group and loc.get("start_seconds",-1)<group["min_seconds"]:
            return False
        if "max_seconds" in group and loc.get("start_seconds",float("inf"))>group["max_seconds"]:
            return False
        if group.get("mime"):
            asset=store.db.execute("SELECT mime FROM assets WHERE id=?",(loc.get("asset_id"),)).fetchone()
            if not asset or not asset[0].startswith(group["mime"]):
                return False
        return True
    covered=[any(match(s,g) for s in sources) for g in case["groups"]]
    valid=all(store.valid_citation(s["citation"],"demo") for s in sources)
    return {"valid_answer_format":correct_format,"decision_correct":decision_correct,
            "answer_pattern_match":pattern_match,"citation_integrity":valid,
            "required_citation_groups":len(covered),"covered_citation_groups":sum(covered),
            "all_required_citation_groups":all(covered),
            "automatic_pass":bool(decision_correct and (not case["answerable"] or (pattern_match and all(covered) and valid))),
            "note":"Pattern/decision/required-citation check; not general entailment or independent answer-quality grading."}

def summarize(records,cases):
    case_map={q["id"]:q for q in cases}
    result={}
    for mode in ("full_context","retrieval","memory"):
        selected=[r for r in records if r["mode"]==mode]
        if not selected:
            continue
        answerable=[r for r in selected if case_map[r["case_id"]]["answerable"]]
        unanswerable=[r for r in selected if not case_map[r["case_id"]]["answerable"]]
        result[mode]={"attempts":len(selected),"automatic_pass":sum(r["evaluation"]["automatic_pass"] for r in selected),
            "answerable_cases":len(answerable),"answerable_automatic_pass":sum(r["evaluation"]["automatic_pass"] for r in answerable),
            "unsupported_cases":len(unanswerable),"correct_declines":sum(r["evaluation"]["decision_correct"] for r in unanswerable),
            "all_required_citations":sum(r["evaluation"]["all_required_citation_groups"] for r in answerable),
            "mean_prompt_tokens":statistics.mean(r["usage"]["prompt_tokens"] for r in selected),
            "mean_completion_tokens":statistics.mean(r["usage"]["completion_tokens"] for r in selected),
            "mean_total_tokens":statistics.mean(sum(r["usage"][k] for k in ("prompt_tokens","completion_tokens")) for r in selected),
            "mean_seconds":statistics.mean(r["seconds"] for r in selected),"total_model_calls":sum(r["model_calls"] for r in selected),
            "total_cached_prompt_tokens":sum(r["usage"]["cached_prompt_tokens"] for r in selected)}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--endpoint",default="http://127.0.0.1:8765/v1")
    p.add_argument("--model",default="mail-agent")
    p.add_argument("--output",default="reports/agent_eval")
    p.add_argument("--limit",type=int)
    p.add_argument("--max-model-calls",type=int,default=4)
    args=p.parse_args()
    output=Path(args.output)
    output.mkdir(parents=True,exist_ok=True)
    cases=read("benchmarks/agent_eval_cases.json")["questions"]
    if args.limit:
        cases=cases[:args.limit]
    Path("artifacts").mkdir(exist_ok=True)
    store,setup=prepare_store(tempfile.mkdtemp(prefix="agent-eval-",dir="artifacts"))
    backend=ChatBackend(args.endpoint,args.model,timeout=600)
    records=[]
    notes=[]
    started=time.perf_counter()
    dump(output/"setup.json",setup)
    try:
        # Both cold arms run before any answering memory is created.
        # Alternate their order by question to avoid always running one arm first.
        for i,case in enumerate(cases):
            modes=("full_context","retrieval") if i%2==0 else ("retrieval","full_context")
            for mode in modes:
                record=answer_question(store,"demo",case["question"],backend,mode,args.max_model_calls)
                record["case_id"]=case["id"]
                record["evaluation"]=evaluate_attempt(record,case,store)
                records.append(record)
                if mode=="retrieval" and record["answer"]:
                    answer=record["answer"]
                    if answer.get("memory_note","").strip() and answer["source_citations"]:
                        notes.append({"question":case["question"],"note":answer["memory_note"][:600],
                                      "citations":[s["citation"] for s in answer["source_citations"][:4]]})
                dump(output/"progress.json",{"completed":len(records),"expected":len(cases)*3,"latest":case["id"],"mode":mode})
                with gzip.open(output/"traces.jsonl.gz","wt",encoding="utf-8") as handle:
                    for row in records:
                        handle.write(encode(row)+"\n")
                print(encode({"case":case["id"],"mode":mode,"pass":record["evaluation"]["automatic_pass"],
                              "tokens":record["usage"],"seconds":record["seconds"]}),flush=True)
        # No labels, scores, or expected answers are used to decide what to remember.
        for note in notes:
            store.remember(note["question"]+"\n"+note["note"],note["citations"],"demo")
        dump(output/"memory_seed.json",notes)
        for case in cases:
            record=answer_question(store,"demo",case["question"],backend,"memory",args.max_model_calls,allow_unreviewed_memory=True)
            record["case_id"]=case["id"]
            record["evaluation"]=evaluate_attempt(record,case,store)
            records.append(record)
            dump(output/"progress.json",{"completed":len(records),"expected":len(cases)*3,"latest":case["id"],"mode":"memory"})
            with gzip.open(output/"traces.jsonl.gz","wt",encoding="utf-8") as handle:
                for row in records:
                    handle.write(encode(row)+"\n")
            print(encode({"case":case["id"],"mode":"memory","pass":record["evaluation"]["automatic_pass"],
                          "tokens":record["usage"],"seconds":record["seconds"]}),flush=True)
        # Additional integrity check: a new message stales every seeded note.
        memory_before=store.stats("demo")
        extra=Path(tempfile.mkdtemp(prefix="agent-eval-update-",dir="artifacts"))/"change.mail.json"
        dump(extra,[{"id":"new","subject":"PROJECT_42 new instruction","body_text":"Use the orange label now. This supersedes the green label."}])
        store.ingest(extra,"demo",MediaConfig(enabled=False))
        memory_after=store.stats("demo")
        assert memory_after["active_notes"]==0 and memory_after["stale_notes"]>=len(notes)
        metrics={"protocol":read("benchmarks/agent_eval_run.json"),"questions":len(cases),"attempts":len(records),
                 "summaries":summarize(records,cases),"elapsed_seconds":time.perf_counter()-started,
                 "memory_notes_created":len(notes),"memory_before_update":memory_before,"memory_after_update":memory_after,
                 "cost_usd":None,"paid_model_api_calls":0 if urlparse(args.endpoint).hostname in {"localhost","127.0.0.1","::1"} else sum(r["model_calls"] for r in records),
                 "cost_note":"Local CPU inference; actual model token counts recorded. Compute and provider bill not priced.",
                 "token_note":"Sum actual backend prompt/completion usage over every model call, including repeated conversation history. KV prompt caching disabled.",
                 "store_path":str(store.root),"scope":"Authored development cases on synthetic mail and prior real OCR/ASR output, text model only."}
        dump(output/"metrics.json",metrics)
        dump(output/"answers.json",[{k:v for k,v in r.items() if k not in {"trace","tools"}} for r in records])
        dump(output/"source_manifest.json",[{k:r[k] for k in ("id","scope","mid","source_key","body")} for r in store.db.execute("SELECT * FROM messages")])
        dump(output/"source_assets.json",[{k:r[k] for k in ("id","message_id","scope","mime","name","sha")} for r in store.db.execute("SELECT * FROM assets")])
        dump(output/"source_units.json",[{k:r[k] for k in ("id","message_id","scope","kind","text","sha","locator")} for r in store.db.execute("SELECT * FROM units")])
        print(json.dumps(metrics["summaries"],indent=2),flush=True)
    finally:
        store.close()
if __name__=="__main__":
    main()

