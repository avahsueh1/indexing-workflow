"""Recompute saved metrics and verify every citation without loading neural models."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from .event_metrics import case_metrics,aggregate
from .event_review import import_reviews

def lines(path):
    data=Path(path).read_bytes()
    if str(path).endswith(".gz"):
        data=gzip.decompress(data)
    return [json.loads(line) for line in data.decode().splitlines() if line.strip()]

def main():
    root=Path("reports/events/evaluation")
    documents={"public":{d["id"]:d for d in lines("data/events/documents.jsonl.gz")},
               "regression":{d["id"]:d for d in lines("data/connections/documents.jsonl")}}
    questions={"public":{q["id"]:q for q in lines("benchmarks/events/questions.jsonl")},
               "regression":{q["id"]:q for q in lines("benchmarks/connections/questions.jsonl")}}
    for q in questions["public"].values():
        for e in q["evidence"]:
            assert documents["public"][e["document_id"]]["text"][e["start"]:e["end"]]==e["text"]
    traces=lines(root/"predictions.jsonl.gz")
    rows=json.loads((root/"case_metrics.json").read_text())
    assert len(rows)==len(traces)==(36+50)*3
    expected={(collection,qid,method) for collection,qs in questions.items() for qid in qs for method in ("legacy","sentence","events")}
    seen=set()
    citations=0
    hit_orders={}
    for trace,row in zip(traces,rows):
        collection,qid,method=trace["collection"],trace["id"],trace["method"]
        key=(collection,qid,method)
        assert key not in seen and key in expected
        seen.add(key)
        response=trace["response"]
        q=questions[collection][qid]
        calc=case_metrics(q,response)
        assert all(row[k]==v for k,v in calc.items())
        hits=[h["citation"]["passage_id"] for h in response["retrieved"]]
        group=(collection,qid)
        assert group not in hit_orders or hit_orders[group]==hits
        hit_orders[group]=hits
        cites=[h["citation"] for h in response["retrieved"]]
        cites += [h["supporting_sentence"] for h in response["retrieved"] if h.get("supporting_sentence")]
        cites += [c[side] for c in response["connections"] for side in ("left","right")]
        for c in cites:
            text=documents[collection][c["document_id"]]["text"]
            assert text[c["start"]:c["end"]]==c["text"]
            assert sha256(c["text"].encode()).hexdigest()==c["sha256"]
            citations+=1
    assert seen==expected
    metrics=json.loads((root/"metrics.json").read_text())
    for key,value in metrics["summaries"].items():
        collection,split,method=key.split("/")
        assert aggregate([r for r in rows if r["collection"]==collection and r["split"]==split and r["method"]==method])==value
    for key,value in metrics["by_domain"].items():
        split,domain,method=key.split("/")
        assert aggregate([r for r in rows if r["collection"]=="public" and r["split"]==split and r["domain"]==domain and r["method"]==method])==value
    manifest=json.loads(Path("data/events/manifest.json").read_text())
    assert sha256(gzip.decompress(Path("data/events/documents.jsonl.gz").read_bytes())).hexdigest()==manifest["documents_uncompressed_sha256"]
    allowed={"id","corpus","title","text","source_url","source_type","published"}
    assert all(set(d)==allowed for d in documents["public"].values())
    assert all(d["corpus"]=="public-event-evaluation" for d in documents["public"].values())
    review=import_reviews(root/"review/judgments.csv",root/"review/mapping_for_analysis.json")
    result={"status":"passed","prediction_rows":len(traces),"checked_citations":citations,
            "identical_retrieval_checks":len(hit_orders),"public_documents":len(documents["public"]),
            "review_status":review["status"],"human_judgments":review["completed"],
            "checks":["all "+str(sum(len(q["evidence"]) for q in questions["public"].values()))+" label spans","all citation slices and hashes","all question/method combinations",
                      "saved case metrics and summaries","identical retrieval order","corpus hash and document schema",
                      "review sheet validation"],"note":"Recomputation verifies arithmetic and provenance, not semantic label correctness."}
    (root/"VALIDATION.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
