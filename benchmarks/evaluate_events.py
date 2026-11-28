"""Frozen comparison: full-document BM25, legacy NLI, sentence NLI, event guard."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time
from indexing_workflow.data import Document,read_documents
from indexing_workflow.connection_index import ConnectionIndex
from indexing_workflow.connections import ConnectionExplorer
from indexing_workflow.claim_verifier import NLIVerifier
from indexing_workflow.event_frames import EventParser
from indexing_workflow.event_checker import EventConnectionExplorer
from indexing_workflow.connection_demo import render
from .event_metrics import case_metrics,aggregate
from .event_review import build_packet

def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]

def dump(path,value):
    Path(path).write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def main():
    root=Path("reports/events/evaluation")
    root.mkdir(parents=True,exist_ok=True)
    config=json.loads(Path("benchmarks/connection_run.json").read_text())
    protocol=json.loads(Path("benchmarks/events/run.json").read_text())
    raw=gzip.decompress(Path("data/events/documents.jsonl.gz").read_bytes())
    manifest=json.loads(Path("data/events/manifest.json").read_text())
    assert hashlib.sha256(raw).hexdigest()==manifest["documents_uncompressed_sha256"]
    public_docs=[Document(**json.loads(line)) for line in raw.decode().splitlines()]
    assert len(public_docs)==manifest["document_count"]==18
    for doc in public_docs:
        source=next(s for s in manifest["sources"] if s["id"]==doc.id)
        assert hashlib.sha256(doc.text.encode()).hexdigest()==source["text_sha256"]
    # Construct/save document-only indexes BEFORE opening evaluation questions.
    indexes={"public":ConnectionIndex(public_docs,config),
             "regression":ConnectionIndex(read_documents("data/connections/documents.jsonl"),config)}
    index_meta={}
    for name,index in indexes.items():
        index_meta[name]=index.save(Path("artifacts/events-index")/name)
    dump(root/"index_manifest.json",index_meta)
    cases={"public":read_jsonl("benchmarks/events/questions.jsonl"),
           "regression":read_jsonl("benchmarks/connections/questions.jsonl")}
    started=time.perf_counter()
    parser=EventParser()
    parser_load=time.perf_counter()-started
    started=time.perf_counter()
    model=NLIVerifier(config)
    model_load=time.perf_counter()-started
    traces,rows=[],[]
    for collection,index in indexes.items():
        explorers={"legacy":ConnectionExplorer(index,model),
                   "sentence":EventConnectionExplorer(index,model,parser,guard=False),
                   "events":EventConnectionExplorer(index,model,parser,guard=True)}
        for q in cases[collection]:
            previous=None
            for method,explorer in explorers.items():
                response=explorer.explore(q["query"],q["claim"],method="bm25",max_per_document=2,top_k=10)
                hits=[h["citation"]["passage_id"] for h in response["retrieved"]]
                assert previous is None or hits==previous,"Retrieval differs across checkers"
                previous=hits
                traces.append({"collection":collection,"id":q["id"],"method":method,"response":response})
                row=case_metrics(q,response)
                row.update(collection=collection,method=method,split=q["split"] if collection=="public" else "regression",
                           domain=q.get("domain","old_assistant_cases"))
                rows.append(row)
            print(collection,q["id"],[(r["method"],r["predicted"]) for r in rows[-3:]],flush=True)
    # Measure 6 public development queries per method with hot models but cleared
    # NLI, wrapper and parsing caches. Report every query, not only an average.
    latency=[]
    dev=[q for q in cases["public"] if q["split"]=="development"]
    timing_cases=[dev[i] for i in (0,4,6,10,12,16)]
    for method in ("legacy","sentence","events"):
        for q in timing_cases:
            model.cache.clear()
            parser.cache.clear()
            explorer=ConnectionExplorer(indexes["public"],model) if method=="legacy" else EventConnectionExplorer(indexes["public"],model,parser,guard=method=="events")
            before=model.model_pairs
            result=explorer.explore(q["query"],q["claim"],max_per_document=2,top_k=10)
            latency.append({"method":method,"id":q["id"],"seconds":result["wall_seconds"],"nli_pairs":model.model_pairs-before})
    with gzip.open(root/"predictions.jsonl.gz","wt",encoding="utf-8") as handle:
        for trace in traces:
            handle.write(json.dumps(trace,ensure_ascii=False)+"\n")
    dump(root/"case_metrics.json",rows)
    summaries={}
    for collection in indexes:
        for split in sorted({r["split"] for r in rows if r["collection"]==collection}):
            for method in protocol["methods"]:
                subset=[r for r in rows if r["collection"]==collection and r["split"]==split and r["method"]==method]
                summaries[f"{collection}/{split}/{method}"]=aggregate(subset)
    domain_metrics={f"{split}/{domain}/{method}":aggregate([r for r in rows if r["collection"]=="public" and r["split"]==split and r["domain"]==domain and r["method"]==method])
                    for split in ("development","heldout") for domain in ("news","research","technical") for method in protocol["methods"]}
    dump(root/"metrics.json",{"summaries":summaries,"by_domain":domain_metrics,
                             "latency_hot_models_cold_caches":latency,
                             "parser_load_seconds":parser_load,"model_load_seconds":model_load,
                             "total_unique_nli_pairs_including_timing":model.model_pairs,
                             "total_nli_seconds_including_timing":model.model_seconds,
                             "external_model_api_calls":0,"external_model_api_cost_usd":0,
                             "compute_cost_usd":None,"cost_note":"GitHub Actions CPU/billing excluded; no claim of zero total cost.",
                             "source_commit":os.environ.get("GITHUB_SHA","local"),
                             "baseline_commit":protocol["baseline_commit"],
                             "corpus_manifest":manifest,"protocol":protocol,
                             "environment":{"python":platform.python_version(),"platform":platform.platform(),"parser":parser.version}})
    dump(root/"review_packet_summary.json",build_packet(cases["public"],[t for t in traces if t["collection"]=="public"],root/"review"))
    for qid in ("artemis-1","starliner-2","sentence-embeddings-1","sqlite-4"):
        for method in protocol["methods"]:
            response=next(t["response"] for t in traces if t["id"]==qid and t["method"]==method)
            (root/f"{qid}-{method}.html").write_text(render(response),encoding="utf-8")
    print(json.dumps(summaries,indent=2))
if __name__=="__main__":
    main()
