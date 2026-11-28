"""Reproducible external benchmarks. Documents are indexed before labels are loaded."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
import csv
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import statistics
import sys
import time
import urllib.request

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

from .data import Document
from .engine import Engine
from .evaluation import citation_valid

METHODS = ("bm25", "semantic", "hybrid", "graph")
CUTOFFS = (5, 10)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def verify_file(path, expected):
    digest = sha256(Path(path).read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"Checksum mismatch: {path}. Expected {expected}, got {digest}")


def download(specs, datasets, raw):
    for name in datasets:
        for spec in specs[name]["files"]:
            path = Path(raw) / name / spec["path"]
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                request = urllib.request.Request(spec["url"], headers={"User-Agent": "indexing-workflow-benchmark/1"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    content = response.read()
                if sha256(content).hexdigest() != spec["sha256"]:
                    raise ValueError(f"Downloaded checksum mismatch for {spec['url']}")
                path.write_bytes(content)
            verify_file(path, spec["sha256"])
            print(f"Verified {name}/{spec['path']}", flush=True)


def load_corpus(name, raw):
    """Accept ONLY corpus files; no questions, answers, or evidence annotations."""
    root = Path(raw) / name
    if name == "multihop":
        rows = read_json(root / "corpus.json")
        docs = []
        for i, row in enumerate(rows):
            metadata = (f"Title: {row['title']}\nAuthor: {row.get('author') or 'Unknown'}\n"
                        f"Source: {row['source']}\nCategory: {row['category']}\nPublished: {row['published_at']}\n")
            docs.append(Document(f"mhr-{i:04d}", name, row["title"], metadata + row["body"],
                                 row["url"], "public_benchmark", row["published_at"]))
    elif name == "scifact":
        rows = read_jsonl(root / "corpus.jsonl")
        docs = [Document(f"sci-{r['_id']}", name, r["title"], r["title"] + "\n" + r["text"],
                         "https://huggingface.co/datasets/BeIR/scifact", "public_benchmark") for r in rows]
    else:
        raise ValueError(f"Unknown corpus {name}")
    if len({d.id for d in docs}) != len(docs) or any(not d.text.strip() for d in docs):
        raise ValueError("Duplicate document IDs or empty documents")
    return docs


def load_questions(name, raw, documents):
    root = Path(raw) / name
    if name == "multihop":
        by_url = {d.source_url: d.id for d in documents}
        if len(by_url) != len(documents):
            raise ValueError("Duplicate article URLs")
        questions = []
        for i, row in enumerate(read_json(root / "MultiHopRAG.json")):
            relevant = sorted({by_url[e["url"]] for e in row["evidence_list"]})
            answerable = row["question_type"] != "null_query"
            if bool(relevant) != answerable:
                raise ValueError(f"Inconsistent evidence/answerability: {i}")
            questions.append({"id": f"mhr-q{i:04d}", "query": row["query"],
                              "category": row["question_type"], "answerable": answerable,
                              "relevant_documents": relevant})
    elif name == "scifact":
        queries = {str(r["_id"]): r["text"] for r in read_jsonl(root / "queries.jsonl")}
        qrels = defaultdict(set)
        with (root / "qrels/test.tsv").open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                if float(row["score"]) > 0:
                    qrels[row["query-id"]].add("sci-" + row["corpus-id"])
        questions = [{"id": "sci-q" + qid, "query": queries[qid], "category": "scientific_claim",
                      "answerable": True, "relevant_documents": sorted(relevant)}
                     for qid, relevant in sorted(qrels.items(), key=lambda item: int(item[0]))]
    else:
        raise ValueError(f"Unknown dataset {name}")
    valid = {d.id for d in documents}
    if len({q["id"] for q in questions}) != len(questions):
        raise ValueError("Duplicate question IDs")
    for q in questions:
        if not set(q["relevant_documents"]) <= valid:
            raise ValueError(f"Unknown gold documents: {q['id']}")
    return questions


def coverage_metrics(document_ids, relevant, k):
    """Unique evidence-document coverage in the first k PASSAGE results.

    Repeated passages from a document get no extra credit. nDCG discounts
    first appearances at their original passage rank; not official BEIR nDCG.
    """
    relevant = set(relevant)
    if not relevant:
        return {"document_recall": None, "all_gold_documents": None,
                "unique_gold_precision": None, "novel_document_ndcg": None}
    found = set()
    dcg = 0.
    for rank, doc in enumerate(document_ids[:k], 1):
        if doc in relevant and doc not in found:
            dcg += 1 / math.log2(rank + 1)
        found.add(doc)
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(k, len(relevant)) + 1))
    return {"document_recall": len(found & relevant) / len(relevant),
            "all_gold_documents": int(relevant <= found),
            "unique_gold_precision": len(found & relevant) / k,
            "novel_document_ndcg": dcg / ideal}


def aggregate(rows):
    positives = [r for r in rows if r["answerable"]]
    negatives = [r for r in rows if not r["answerable"]]
    def mean(values):
        return statistics.mean(values) if values else None
    tp = sum(r["abstained"] for r in negatives)
    fp = sum(r["abstained"] for r in positives)
    return {"queries": len(rows), "answerable": len(positives), "unanswerable": len(negatives),
            **{key: mean([r[key] for r in positives]) for key in
               ("document_recall", "all_gold_documents", "unique_gold_precision", "novel_document_ndcg")},
            "abstention_recall": tp / len(negatives) if negatives else None,
            "abstention_precision": tp / (tp + fp) if tp + fp else None,
            "false_abstention_rate": fp / len(positives) if positives else None,
            "unsupported_accepted": len(negatives) - tp,
            "answerable_rejected": fp,
            "median_query_ms": statistics.median(r["latency_ms"] for r in rows),
            "p95_query_ms": float(np.percentile([r["latency_ms"] for r in rows], 95))}


def paired_comparison(rows, k):
    lookup = {(r["question_id"], r["method"]): r for r in rows if r["k"] == k and r["answerable"]}
    rng = np.random.default_rng(42)
    result = {}
    for metric in ("document_recall", "all_gold_documents"):
        delta = np.array([r[metric] - lookup[(qid, "hybrid")][metric]
                          for (qid, method), r in lookup.items() if method == "graph"])
        # Paired query bootstrap; related queries are not independent stories.
        samples = [float(rng.choice(delta, size=len(delta), replace=True).mean()) for _ in range(2000)]
        result[metric] = {"graph_minus_hybrid": float(delta.mean()),
                          "query_bootstrap_95_percent_interval": np.percentile(samples, [2.5, 97.5]).tolist(),
                          "wins": int((delta > 0).sum()), "ties": int((delta == 0).sum()),
                          "losses": int((delta < 0).sum())}
    return result


def run_dataset(name, raw, output, artifacts, specs, semantic="sparse_lsi"):
    out = Path(output) / name
    out.mkdir(parents=True, exist_ok=True)
    artifact = Path(artifacts) / name
    # Verify only corpus bytes before building. Gold is loaded after save.
    corpus_spec = next(f for f in specs[name]["files"] if f["path"].startswith("corpus."))
    verify_file(Path(raw) / name / corpus_spec["path"], corpus_spec["sha256"])
    docs = load_corpus(name, raw)
    if len(docs) != specs[name]["expected_documents"]:
        raise ValueError(f"Wrong document count for {name}: {len(docs)}")
    print(f"Indexing {name}: {len(docs)} full documents", flush=True)
    engine = Engine(docs, semantic=semantic, max_words=160)
    save_start = time.perf_counter()
    engine.save(artifact / "index", include_graph_links=False)
    serialization_seconds = time.perf_counter() - save_start
    for spec in specs[name]["files"]:
        verify_file(Path(raw) / name / spec["path"], spec["sha256"])
    questions = load_questions(name, raw, docs)
    if len(questions) != specs[name]["expected_queries"]:
        raise ValueError(f"Wrong query count for {name}: {len(questions)}")
    write_json(artifact / "evaluation_questions.json", questions)
    documents = {d.id: d for d in docs}
    passages = {p.id: p for p in engine.passages}
    rows, paths = [], {}
    valid_citations = returned_citations = 0
    for method in METHODS:
        engine.search(questions[0]["query"], method, top_k=10)  # unscored warmup
    print(f"Evaluating {name}: {len(questions)} queries x 4 methods", flush=True)
    evaluation_start = time.perf_counter()
    with (out / "predictions.jsonl").open("w", encoding="utf-8") as handle:
        for index, q in enumerate(questions):
            # Rotate order to reduce systematic timing order effects.
            order = METHODS[index % 4:] + METHODS[:index % 4]
            for method in order:
                response = engine.search(q["query"], method, top_k=10)
                hits = response["results"]
                ids = [r["document_id"] for r in hits]
                for k in CUTOFFS:
                    rows.append({"question_id": q["id"], "category": q["category"], "method": method,
                                 "k": k, "answerable": q["answerable"],
                                 **coverage_metrics(ids, q["relevant_documents"], k),
                                 "abstained": response["abstained"], "latency_ms": response["latency_ms"]})
                for hit in hits:
                    valid_citations += citation_valid(hit, documents)
                    returned_citations += 1
                    path = hit["graph_path"]
                    if method == "graph" and path:
                        key = "|".join([name, path["from_passage"], path["to_passage"], path["entity_id"]])
                        paths.setdefault(key, {"sample_key": sha256(key.encode()).hexdigest(),
                                               "question_id": q["id"], "query": q["query"], **path})
                prediction = {"question_id": q["id"], "method": method, "abstained": response["abstained"],
                              "query_token_coverage": response["query_token_coverage"],
                              "latency_ms": response["latency_ms"],
                              "results": [{"passage_id": h["id"], "document_id": h["document_id"],
                                           "score": h["score"], "graph_path": h["graph_path"]} for h in hits]}
                handle.write(json.dumps(prediction) + "\n")
            if (index + 1) % 250 == 0:
                print(f"{name}: {index + 1}/{len(questions)}", flush=True)
    with (out / "per_question.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metrics = {method: {str(k): aggregate([r for r in rows if r["method"] == method and r["k"] == k])
                        for k in CUTOFFS} for method in METHODS}
    categories = {category: {method: {str(k): aggregate([r for r in rows if r["method"] == method and r["k"] == k and r["category"] == category])
                                      for k in CUTOFFS} for method in METHODS}
                  for category in sorted({q["category"] for q in questions})}
    summary = {"dataset": name, "created_utc": datetime.now(timezone.utc).isoformat(),
               "index": engine.metadata, "serialization_seconds": serialization_seconds,
               "evaluation_seconds": time.perf_counter() - evaluation_start,
               "index_disk_bytes": sum(p.stat().st_size for p in (artifact / "index").rglob("*") if p.is_file()),
               "question_count": len(questions), "question_types": dict(Counter(q["category"] for q in questions)),
               "source_manifest": specs[name], "protocol": read_json("benchmarks/protocol.json"),
               "protocol_sha256": sha256(Path("benchmarks/protocol.json").read_bytes()).hexdigest(),
               "runtime": {"python": sys.version, "numpy": np.__version__, "platform": platform.platform()},
               "metrics": metrics, "by_category": categories,
               "graph_vs_hybrid": {str(k): paired_comparison(rows, k) for k in CUTOFFS},
               "citation_integrity": valid_citations / returned_citations if returned_citations else None,
               "citation_count": returned_citations, "distinct_returned_graph_paths": len(paths),
               "metric_scope": "Unique gold documents in top-k passages. Does not establish passage entailment or answer correctness.",
               "cost": {"paid_api_calls": 0, "api_usd": 0, "llm_tokens": 0,
                        "excludes": "hardware, electricity, data transfer, development and review labor"}}
    write_json(out / "metrics.json", summary)
    review = []
    for path in sorted(paths.values(), key=lambda row: row["sample_key"])[:15 if name == "multihop" else 10]:
        entity = engine.graph.entities[path["entity_id"]]
        review.append({"dataset": name, **path, "entity": entity["canonical"],
                       "labels": sorted(entity["labels"]),
                       "origin": asdict(passages[path["from_passage"]]),
                       "target": asdict(passages[path["to_passage"]])})
    write_json(artifact / "review_candidates.json", review)
    write_dataset_report(summary, out / "RESULTS.md")
    print(f"Saved {out / 'RESULTS.md'}", flush=True)
    return summary


def write_dataset_report(s, path):
    lines = [f"# {s['dataset']} measured results", "", f"Run: {s['created_utc']}", "",
             f"{s['index']['document_count']} full documents; {s['index']['passage_count']} passages; {s['question_count']} questions.", "",
             "Each result is a passage (up to 160 words). Recall and all-gold coverage count unique labeled documents represented in the first k passages. Repeated passages from one document receive no extra credit. These scores do not verify that a returned passage supports the answer, and are not directly comparable to document-ranked BEIR leaderboard scores.", "",
             "| Method | k | Gold-document recall | All gold documents | Novel-document nDCG | Median ms | p95 ms |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for method in METHODS:
        for k in CUTOFFS:
            m = s["metrics"][method][str(k)]
            lines.append(f"| {method} | {k} | " + " | ".join(f"{m[x]:.4f}" for x in ("document_recall", "all_gold_documents", "novel_document_ndcg", "median_query_ms", "p95_query_ms")) + " |")
    lines += ["", "Semantic is corpus-trained sparse TF-IDF + 64-dimensional randomized SVD, not a pretrained neural encoder. The same frozen settings are used for both corpora. Timings are one warm-process query pass; k=5 is the prefix of the same k=10 call. Semantic calls also compute BM25 for the existing abstention gate.", "",
              "## Unsupported questions", "", "| Method | Correctly declined / null | False rejection / answerable |",
              "|---|---:|---:|"]
    for method in METHODS:
        m = s["metrics"][method]["10"]
        recall = f"{m['abstention_recall']:.4f}" if m['abstention_recall'] is not None else "N/A (no labeled null queries)"
        lines.append(f"| {method} | {recall} | {m['false_abstention_rate']:.4f} |")
    lines += ["", "The pre-existing gate checks lexical presence and 25% query-token coverage in the first three passages. It is not a factual verifier. Unanswerable questions are excluded from retrieval averages. SciFact's test qrels contain only queries with relevant documents; unjudged queries are not treated as unanswerable.", "",
              "## Graph compared with hybrid", "", "| k | Metric | Graph minus hybrid | Paired query bootstrap 95% interval | Wins / ties / losses |", "|---|---|---:|---|---|"]
    for k, comparisons in s["graph_vs_hybrid"].items():
        for metric, c in comparisons.items():
            lo, hi = c["query_bootstrap_95_percent_interval"]
            lines.append(f"| {k} | {metric} | {c['graph_minus_hybrid']:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {c['wins']} / {c['ties']} / {c['losses']} |")
    lines += ["", "Intervals resample questions, not independent events; shared documents and related queries limit their interpretation.", "", "## Indexing and costs", "",
              f"Index construction: {s['index']['index_seconds']:.3f} s. Serialization: {s['serialization_seconds']:.3f} s. Saved index: {s['index_disk_bytes'] / 1024**2:.2f} MiB.", "",
              "| Stage | Seconds |", "|---|---:|"]
    for stage, seconds in s["index"]["stage_seconds"].items():
        lines.append(f"| {stage} | {seconds:.3f} |")
    lines += ["", "BM25 indexing needs chunking + BM25; semantic needs chunking + semantic; hybrid needs both; graph adds the graph stage. The reported total builds all four shared components once.", "",
              f"Paid API calls: 0. API charges: $0. LLM tokens: 0. This excludes hardware, electricity, transfer, and labor. Mechanical citation integrity: {s['citation_integrity']:.4f} over {s['citation_count']} returned passages; no claim-entailment or generated-answer score is implied.", "",
              "## Provenance and reproduction", "", s["source_manifest"]["provenance"], "",
              f"Corpus fingerprint: `{s['index']['corpus_sha256']}`", "",
              f"Run `python -m indexing_workflow.benchmarks download --dataset {s['dataset']}` then `python -m indexing_workflow.benchmarks run --dataset {s['dataset']} --out reports/reproduced-benchmarks` from the repo root.", "",
              "Raw corpus and gold files remain separate under data/raw (ignored by Git). Only normalized documents, vectors, metadata and mention graph are saved inside the index. The compact graph omits quadratic passage-pair materialization; incidence lists retain traversal information. Full per-question metrics, category breakdowns and prediction IDs accompany this report.", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["download", "run"])
    parser.add_argument("--dataset", choices=["multihop", "scifact", "both"], default="both")
    parser.add_argument("--raw", default="data/raw")
    parser.add_argument("--out", default="reports/benchmarks")
    parser.add_argument("--artifacts", default="artifacts/benchmarks")
    args = parser.parse_args(argv)
    datasets = ("multihop", "scifact") if args.dataset == "both" else (args.dataset,)
    specs = read_json("benchmarks/sources.json")
    if args.command == "download":
        download(specs, datasets, args.raw)
    else:
        for name in datasets:
            run_dataset(name, args.raw, args.out, args.artifacts, specs)


if __name__ == "__main__":
    main()
