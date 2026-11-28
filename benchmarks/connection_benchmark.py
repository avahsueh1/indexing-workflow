"""Frozen diversity and explicit-claim experiments; labels never enter indexes."""
import argparse
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
import statistics
import subprocess
import time
import numpy as np
from indexing_workflow.benchmarks import coverage_metrics, read_json, read_jsonl, write_json
from indexing_workflow.connection_index import ConnectionIndex, load_encoder
from indexing_workflow.connection_demo import render
from indexing_workflow.connections import ConnectionExplorer
from indexing_workflow.claim_verifier import NLIVerifier
from indexing_workflow.data import read_documents
from indexing_workflow.diversity import diversify
from indexing_workflow.neural_benchmark import prepare, corpus, questions
from indexing_workflow.neural_workflow import gate

def average(rows, key):
    values = [r[key] for r in rows if r[key] is not None]
    return statistics.mean(values) if values else None

def provenance(config):
    return {"config": config, "config_sha256": sha256(Path("benchmarks/connection_run.json").read_bytes()).hexdigest(),
            "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "python": platform.python_version(), "packages": subprocess.check_output(["python", "-m", "pip", "freeze"], text=True).splitlines(),
            "api_calls": 0, "api_usd": 0, "cost_excludes": "CPU/CI billing, electricity, downloads and labor"}

def paired(values, config):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(config["bootstrap_seed"])
    draws = [float(rng.choice(values, len(values), replace=True).mean()) for _ in range(config["bootstrap_samples"])]
    return {"mean_delta": float(values.mean()), "query_bootstrap_95_interval": np.percentile(draws, [2.5,97.5]).tolist(),
            "wins": int((values > 0).sum()), "ties": int((values == 0).sum()), "losses": int((values < 0).sum())}

def diversity_run(args, config):
    out = Path(args.output)/"diversity"/args.dataset
    out.mkdir(parents=True, exist_ok=True)
    source = prepare(args.dataset, args.raw, read_json("benchmarks/neural_run.json"))
    docs = corpus(args.dataset, args.raw)
    start = time.perf_counter()
    encoder = load_encoder(config)
    model_load = time.perf_counter()-start
    index = ConnectionIndex(docs, config, encoder)
    metadata = index.save(Path(args.artifacts)/"diversity"/args.dataset)
    # Labels enter only after persisting the document-only index.
    qs = questions(args.dataset, args.raw, docs)
    started = time.perf_counter()
    vectors = index.encode_queries([q["query"] for q in qs])
    rows, predictions, timings = [], [], {}
    for qi, q in enumerate(qs):
        for method in ("bm25", "hybrid"):
            rank = index.ranking(q["query"], method, vectors[qi])
            for cap in config["document_caps"]:
                selected = diversify(rank, index.passages, config["top_k"], cap)
                key = "none" if cap is None else str(cap)
                ids = [index.passages[i].document_id for i, _ in selected]
                predictions.append({"question_id": q["id"], "method": method, "cap": key,
                                    "results": [{"passage_id": index.passages[i].id, "document_id": index.passages[i].document_id,
                                                 "start": index.passages[i].start, "end": index.passages[i].end, "score": score} for i, score in selected]})
                for k in (5,10):
                    rows.append({"question_id": q["id"], "method": method, "cap": key, "k": k, "answerable": q["answerable"],
                                 "returned": len(ids[:k]), "distinct_documents": len(set(ids[:k])),
                                 **coverage_metrics(ids, q["relevant_documents"], k)})
    elapsed = time.perf_counter()-started
    for method in ("bm25", "hybrid"):
        for cap in config["document_caps"]:
            values = []
            for q in qs[:10]:
                start = time.perf_counter()
                index.search(q["query"], method, config["top_k"], cap)
                values.append(1000*(time.perf_counter()-start))
            timings[method+"/"+str(cap)] = {"n": len(values), "median_ms": statistics.median(values), "p95_ms": float(np.percentile(values,95))}
    metrics, comparisons = {}, {}
    fields = ("document_recall", "all_gold_documents", "unique_gold_precision", "novel_document_ndcg", "returned", "distinct_documents")
    lookup = {(r["question_id"], r["method"], r["cap"], r["k"]): r for r in rows}
    for method in ("bm25","hybrid"):
        metrics[method], comparisons[method] = {}, {}
        for cap in ("none","2","1"):
            metrics[method][cap] = {str(k): {field: average([r for r in rows if r["method"]==method and r["cap"]==cap and r["k"]==k and r["answerable"]], field) for field in fields} for k in (5,10)}
            if cap != "none":
                comparisons[method][cap] = {str(k): {field: paired([lookup[(q["id"],method,cap,k)][field]-lookup[(q["id"],method,"none",k)][field] for q in qs if q["answerable"]], config) for field in ("document_recall","all_gold_documents")} for k in (5,10)}
    summary = {**provenance(config), "dataset": args.dataset, "source": source, "index": metadata, "questions": len(qs),
               "metrics": metrics, "comparisons": comparisons, "model_load_seconds": model_load, "evaluation_seconds": elapsed,
               "standalone_timing": timings, "rankings": len(predictions), "metric_rows": len(rows),
               "scope": "Gold-document coverage in top-k passages, not passage entailment. Same top-100 candidate pool and passage policy for each cap. Relative to this experiment's baseline, not the old depth-30 benchmark."}
    write_json(out/"metrics.json", summary)
    for filename, records in (("predictions.jsonl.gz",predictions),("per_question.jsonl.gz",rows)):
        with gzip.open(out/filename, "wt", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False)+"\n")
    text = "# Document diversity: "+args.dataset+"\n\n"+summary["scope"]+"\n\n| Method | Max per document | Recall@5 | Recall@10 | All gold@10 | Distinct documents@10 |\n|---|---:|---:|---:|---:|---:|\n"
    for method, caps in metrics.items():
        for cap, v in caps.items():
            text += f"| {method} | {cap} | {v['5']['document_recall']:.4f} | {v['10']['document_recall']:.4f} | {v['10']['all_gold_documents']:.4f} | {v['10']['distinct_documents']:.2f} |\n"
    text += "\nHard document caps can mechanically improve this document-level metric while losing useful passages from a document. Consult the separate explicit-claim evaluation and inspect real evidence before changing defaults.\n"
    (out/"RESULTS.md").write_text(text, encoding="utf-8")
    print(json.dumps({"dataset":args.dataset,"rankings":len(predictions),"metrics":metrics}, indent=2), flush=True)

def fresh_run(args, config):
    out = Path(args.output)/"fresh"
    out.mkdir(parents=True, exist_ok=True)
    docs = read_documents("data/connections/documents.jsonl")
    index = ConnectionIndex(docs, config)
    metadata = index.save(Path(args.artifacts)/"fresh")
    rows = read_jsonl("benchmarks/connections/questions.jsonl")
    assert len(rows) == 50 and len(docs) == 66
    assert {r["group"] for r in rows if r["split"]=="development"}.isdisjoint({r["group"] for r in rows if r["split"]=="heldout"})
    valid_ids = {d.id for d in docs}
    assert all(set(r["required_documents"]) <= valid_ids for r in rows)
    verifier = NLIVerifier(config)
    explorer = ConnectionExplorer(index, verifier)
    all_predictions, scores, audit = [], [], []
    started = time.perf_counter()
    for q in rows:
        for cap in config["document_caps"]:
            label = "none" if cap is None else str(cap)
            response = explorer.explore(q["query"], q["claim"], max_per_document=cap)
            ids = [x["citation"]["document_id"] for x in response["retrieved"]]
            assessed = {x["citation"]["document_id"] for x in response["retrieved"] if x["claim_assessment"]["decision"] in {"supported","refuted"}}
            expected = set(q["required_documents"])
            accepted = [c for c in response["connections"] if c["assessment"]=="model_supported_candidate"]
            correct = [c for c in accepted if {c["left"]["document_id"],c["right"]["document_id"]} == expected and c["relation"]==q["gold_connection"]]
            hits = index.search(q["query"]+" "+q["claim"], top_k=config["top_k"], max_per_document=cap)
            declined, coverage = gate(q["claim"], hits, index.passages, index.ranking(q["query"]+" "+q["claim"]))
            score = {"question_id":q["id"],"group":q["group"],"split":q["split"],"cap":label,"gold":q["gold_decision"],
                     "prediction":response["claim_status"],"correct_decision":response["claim_status"]==q["gold_decision"],
                     "legacy_declined":declined,"nli_declined":response["claim_status"]=="insufficient_evidence",
                     "gold_document_recall_at_10":len(expected & set(ids))/len(expected) if expected else None,
                     "all_required_documents":expected <= set(ids) if expected else None,
                     "all_required_documents_model_assessed":expected <= assessed if expected else None,
                     "accepted_connections":len(accepted),"correct_connections":len(correct),
                     "has_correct_connection":bool(correct) if q["gold_connection"] else None,
                     "wall_seconds":response["wall_seconds"]}
            scores.append(score)
            all_predictions.append({"question_id":q["id"],"split":q["split"],"cap":label,"response":response})
            if cap == 2:
                for c in accepted:
                    audit.append({"question_id":q["id"],"split":q["split"],"gold":q["gold_decision"],
                                  "expected_documents":q["required_documents"],"expected_relation":q["gold_connection"],
                                  "connection":c,"label_correct":c in correct})
                if q["id"] in {"fiction-mira-main","fiction-helix-main","public-q07","public-q06"}:
                    (out/(q["id"]+".html")).write_text(render(response), encoding="utf-8")
                    write_json(out/(q["id"]+".json"), response)
    metrics = {}
    for split in ("development","heldout","public_check"):
        metrics[split] = {}
        for cap in ("none","2","1"):
            selected = [s for s in scores if s["split"]==split and s["cap"]==cap]
            nulls = [s for s in selected if s["gold"]=="insufficient_evidence"]
            positive = [s for s in selected if s["gold"]!="insufficient_evidence"]
            emitted = sum(s["accepted_connections"] for s in selected)
            metrics[split][cap] = {"cases":len(selected),"decision_accuracy":average(selected,"correct_decision"),
                                  "nli_unsupported_recall":average(nulls,"nli_declined"),"nli_false_decline":average(positive,"nli_declined"),
                                  "legacy_unsupported_recall":average(nulls,"legacy_declined"),"legacy_false_decline":average(positive,"legacy_declined"),
                                  "gold_document_recall_at_10":average(selected,"gold_document_recall_at_10"),
                                  "all_required_documents":average(selected,"all_required_documents"),
                                  "all_required_documents_model_assessed":average(selected,"all_required_documents_model_assessed"),
                                  "connection_recall":average(selected,"has_correct_connection"),
                                  "connection_precision":sum(s["correct_connections"] for s in selected)/emitted if emitted else None,
                                  "accepted_connections":emitted,"correct_connections":sum(s["correct_connections"] for s in selected),
                                  "confusion":dict(Counter(s["gold"]+" -> "+s["prediction"] for s in selected))}
    unique = {}
    for a in audit:
        c = a["connection"]
        key = a["question_id"]+"|"+c["left"]["document_id"]+"|"+c["right"]["document_id"]
        unique.setdefault(key,a)
    audit = [unique[k] for k in sorted(unique,key=lambda x:sha256(x.encode()).hexdigest())[:25]]
    summary = {**provenance(config),"index":metadata,"metrics":metrics,"case_count":len(rows),"query_variants":len(scores),
               "documents_sha256":sha256(Path("data/connections/documents.jsonl").read_bytes()).hexdigest(),
               "labels_sha256":sha256(Path("benchmarks/connections/questions.jsonl").read_bytes()).hexdigest(),
               "evaluation_seconds":time.perf_counter()-started,"nli_unique_pairs":verifier.model_pairs,"nli_seconds":verifier.model_seconds,
               "skipped_long_pairs":sum(v["assessment"]=="not_assessed" for v in verifier.cache.values()),
               "scope":"Assistant-authored atomic-claim diagnostic; not independent annotation or arbitrary-question answerability. Exact source offsets checked below."}
    for pred in all_predictions:
        for hit in pred["response"]["retrieved"]:
            c = hit["citation"]
            d = next(d for d in docs if d.id==c["document_id"])
            assert d.text[c["start"]:c["end"]]==c["text"]
            assert sha256(c["text"].encode()).hexdigest()==c["sha256"]
    write_json(out/"metrics.json",summary)
    write_json(out/"case_metrics.json",scores)
    write_json(out/"audit_candidates.json",audit)
    with gzip.open(out/"predictions.jsonl.gz","wt",encoding="utf-8") as stream:
        for row in all_predictions:
            stream.write(json.dumps(row,ensure_ascii=False)+"\n")
    print(json.dumps({"metrics":metrics,"nli_unique_pairs":verifier.model_pairs,"audit_candidates":len(audit)},indent=2),flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment",choices=["diversity","fresh"])
    parser.add_argument("--dataset",choices=["multihop","scifact","nfcorpus"])
    parser.add_argument("--raw",default="data/raw")
    parser.add_argument("--output",default="reports/connections")
    parser.add_argument("--artifacts",default="artifacts/connections")
    args = parser.parse_args()
    config = read_json("benchmarks/connection_run.json")
    if args.experiment=="diversity":
        if not args.dataset:
            parser.error("--dataset required")
        diversity_run(args,config)
    else:
        fresh_run(args,config)

if __name__=="__main__":
    main()
