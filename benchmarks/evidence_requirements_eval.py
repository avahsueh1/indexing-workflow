"""Synthetic retrieval diagnostic; no model, OCR or ASR is run.

Media rows below are explicitly authored extraction stubs, not real media
outputs. This tests retrieval/metadata enforcement, not recognition quality.
"""
import json
from pathlib import Path
import tempfile
import time
from indexing_workflow.mail_harness.agent import AgentEvidence
from indexing_workflow.mail_harness.coverage import prepare
from indexing_workflow.mail_harness.mail import digest
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore,encode


def build(root,threads=40):
    root=Path(root)
    messages=[]
    for p in range(threads):
        entity=f"PROJECT_{9000+p}"
        for j in range(8):
            messages.append({"id":f"p{p}-{j}","subject":entity+" dispatch discussion",
                "in_reply_to":f"p{p}-{j-1}" if j else "",
                "sent_at":f"2025-{1+p%4:02d}-{1+j:02d}T10:00:00Z",
                "participants":{"From":[f"PERSON_{10+p%7}"]},
                "body_text":f"{entity} dispatch review: gate, label, arrival, recording and schedule. "+
                    ("The current shipping label is amber." if j==6 else "Please review the arrival schedule and delivery gate.")})
    source=root/"synthetic.mail.json"
    source.write_text(json.dumps(messages),encoding="utf-8")
    store=EvidenceStore(root/"store")
    store.ingest(source,"synthetic",MediaConfig(enabled=False))
    gold={}
    for p in range(threads):
        mid=store.db.execute("SELECT id FROM messages WHERE mid=?",(f"p{p}-7",)).fetchone()[0]
        entity=f"PROJECT_{9000+p}"
        for medium in ("image","video"):
            aid=f"fixture-{p}-{medium}"
            # Metadata-only stub: never claim that this represents viewed media.
            result=encode({"status":"synthetic_stub","coverage":{},"frames":[],"errors":["No original media: authored retrieval test stub"]})
            store.db.execute("INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?)",(aid,mid,"synthetic",digest(aid),aid,medium+"/test-stub",None,"",result))
        rows=[("image","ocr",None,f"Delivery gate K{p}"),
              ("video","transcript",3,f"The shipment arrives on weekday code W{p}."),
              ("video","ocr",2,f"Dispatch status READY {p}"),
              ("video","ocr",6,f"Dispatch status DELAYED {p}")]
        gold[p]={}
        for medium,kind,second,text in rows:
            aid=f"fixture-{p}-{medium}"
            loc={"asset_id":aid,"extraction":"synthetic_test_stub","verified":False}
            if second is not None:
                loc.update(start_seconds=second,end_seconds=second+2 if kind=="transcript" else second)
            suffix=kind+str(second)
            store._unit(mid,"synthetic",kind,text,loc,True,aid,suffix)
            uid=store.db.execute("SELECT id FROM units WHERE asset_id=? AND kind=? AND text=?",(aid,kind,text)).fetchone()[0]
            gold[p][suffix]=uid
    store._bump("synthetic")
    store.db.commit()
    cases=[]
    for p in range(min(12,threads)):
        entity=f"PROJECT_{9000+p}"
        image={"query":entity+" delivery gate","entity":entity,"kind":"ocr","mime":"image"}
        speech={"query":entity+" arrival weekday","entity":entity,"kind":"transcript","mime":"video"}
        frame={"query":entity+" dispatch status","entity":entity,"kind":"ocr","mime":"video","seconds":2}
        for tag,question,requirements,expected in [
            ("both",f"For {entity}, give the picture's gate and the recording's arrival weekday.",[image,speech],[gold[p]["ocrNone"],gold[p]["transcript3"]]),
            ("frame",f"What dispatch status is visible at two seconds for {entity}?",[frame],[gold[p]["ocr2"]]),
            ("missing",f"What is shown at nine seconds for {entity}?",[{**frame,"seconds":9}],[])]:
            cases.append({"id":f"{p}-{tag}","question":question,"requirements":requirements,"gold_units":expected})
    return store,cases


def main():
    results=[]
    with tempfile.TemporaryDirectory() as directory:
        start=time.perf_counter()
        store,cases=build(directory)
        setup_seconds=time.perf_counter()-start
        try:
            for case in cases:
                for variant in ("retrieval","required_evidence"):
                    bridge=AgentEvidence(store,"synthetic",memory_enabled=False)
                    store.db.execute("DELETE FROM query_cache WHERE scope='synthetic'")
                    store.db.commit()
                    start=time.perf_counter()
                    initial=bridge.search(case["question"])
                    packet=initial if variant=="retrieval" else {"initial":initial,"coverage":prepare(bridge,case["requirements"])}
                    visible={v["id"] for v in bridge.seen.values()}
                    results.append({"case_id":case["id"],"variant":variant,"answerable":bool(case["gold_units"]),
                        "all_gold_visible":bool(case["gold_units"]) and set(case["gold_units"])<=visible,
                        "visible_units":len(visible),"packet_chars":len(encode(packet)),"tool_calls":len(bridge.tool_events),
                        "seconds":time.perf_counter()-start,
                        "missing_requirements":len(packet["coverage"]["missing_structural_evidence"]) if variant=="required_evidence" else None})
            summaries={}
            constrained=[r for r in results if r["variant"]=="required_evidence"]
            assert all(r["all_gold_visible"] for r in constrained if r["answerable"])
            assert all(r["missing_requirements"]==1 for r in constrained if not r["answerable"])
            for variant in ("retrieval","required_evidence"):
                rows=[r for r in results if r["variant"]==variant]
                summaries[variant]={"answerable_cases":sum(r["answerable"] for r in rows),
                    "all_gold_visible":sum(r["all_gold_visible"] for r in rows),
                    "mean_packet_chars":sum(r["packet_chars"] for r in rows)/len(rows),
                    "mean_tool_calls":sum(r["tool_calls"] for r in rows)/len(rows),
                    "mean_seconds":sum(r["seconds"] for r in rows)/len(rows)}
            output={"synthetic_only":True,"threads":40,"emails":320,"authored_extraction_stubs":160,
                "questions":len(cases),"model_calls":0,"model_tokens":None,"setup_seconds":setup_seconds,
                "limits":"Structural retrieval diagnostic with caller-specified requirements. No LLM answer-quality, token-saving, OCR/ASR or real Lindo validation claim.",
                "summaries":summaries,"results":results}
            path=Path("reports/evidence_requirements/metrics.json")
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(summaries,indent=2))
        finally:
            store.close()


if __name__=="__main__":
    main()
