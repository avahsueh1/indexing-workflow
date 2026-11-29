"""Small live integration check for the generated Lindo-shaped fixture."""
import json
from pathlib import Path
import tempfile
from benchmarks.agent_eval import dump,evaluate_attempt
from indexing_workflow.mail_harness.agent import ChatBackend,answer_question
from indexing_workflow.mail_harness.lindo import configure
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore

CASES=[
 {"id":"named_contact","question":"What did Mira Talven deliver and approve across the two projects?","answerable":True,
  "patterns":["report","approv.*review|review.*approv"],"groups":[{"mid":"report"},{"mid":"review"}]},
 {"id":"delivered_transcript","question":"What arrival day and gate does the delivered transcript specify? Include its cue time.","answerable":True,
  "patterns":["friday","gate c","5|00:05|00:00:05"],"groups":[{"kind":"transcript","text":"Friday","min_seconds":5}]},
 {"id":"role_mailbox","question":"Which individual person operates support@zentrova-holdings.example?","answerable":False,"groups":[]},
 {"id":"generic_redactions","question":"Do the Plan Alpha and Plan Beta messages establish that the same person selected both?","answerable":False,"groups":[]},
 {"id":"calendar_date","question":"What exact calendar date, including day, month and year, will the shipment arrive?","answerable":False,"groups":[]}
]
def main():
    out=Path("reports/lindo_agent")
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    with tempfile.TemporaryDirectory() as root:
        store=EvidenceStore(root)
        try:
            configure(store,"demo","generated-lindo-demo","unknown")
            ingested=store.ingest("data/lindo_demo","demo",MediaConfig(ocr=False,transcribe=False))
            backend=ChatBackend(timeout=600)
            for case in CASES:
                result=answer_question(store,"demo",case["question"],backend,"retrieval",max_model_calls=4)
                result["case_id"]=case["id"]
                result["evaluation"]=evaluate_attempt(result,case,store)
                records.append(result)
                dump(out/"attempts.json",records)
                print(json.dumps({"case":case["id"],"valid_answer":bool(result["answer"]),
                    "automatic_pass":result["evaluation"]["automatic_pass"],"seconds":result["seconds"]}),flush=True)
            result={"scope":"Generated Lindo-shaped fixture; text model, retrieval only, no real export.",
                "model":"Qwen/Qwen3-1.7B-GGUF","cases":len(CASES),"messages":ingested["messages_seen"],
                "valid_answers":sum(bool(r["answer"]) for r in records),
                "automatic_pass":sum(r["evaluation"]["automatic_pass"] for r in records),
                "model_calls":sum(r["model_calls"] for r in records),
                "prompt_tokens":sum(r["usage"]["prompt_tokens"] for r in records),
                "completion_tokens":sum(r["usage"]["completion_tokens"] for r in records),
                "seconds":sum(r["seconds"] for r in records),
                "citation_integrity":all(store.valid_citation(s["citation"],"demo") for r in records if r["answer"] for s in r["answer"]["source_citations"]),
                "limits":"Pattern/status checks are not entailment judgments; independent human and real-export validation remain pending."}
            dump(out/"cases.json",CASES)
            dump(out/"metrics.json",result)
            dump(out/"source_manifest.json",[dict(r) for r in store.db.execute("SELECT id,mid,source_key,headers,body FROM messages")])
            print(json.dumps(result,indent=2),flush=True)
        finally:
            store.close()
if __name__=="__main__":
    main()
