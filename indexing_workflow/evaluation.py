"""Development evaluation. Gold labels are used only after retrieval."""
from __future__ import annotations

from collections import defaultdict
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import statistics
import sys

import numpy as np


def retrieval_metrics(ids, relevant, groups, k):
    relevant = set(relevant)
    hits = [int(pid in relevant) for pid in ids[:k]]
    dcg = sum(v / math.log2(i + 2) for i, v in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    found = set(ids[:k])
    covered = sum(bool(set(group) & found) for group in groups)
    return {"precision_at_k": sum(hits) / k,
            "recall_at_k": len(found & relevant) / len(relevant) if relevant else 0,
            "mrr_at_k": next((1 / (i + 1) for i, hit in enumerate(hits) if hit), 0),
            "ndcg_at_k": dcg / ideal if ideal else 0,
            "evidence_group_coverage": covered / len(groups) if groups else 0,
            "all_evidence_groups": int(covered == len(groups)) if groups else 0}


def citation_valid(result, documents):
    cite = result["citation"]
    doc = documents[cite["document_id"]]
    return (doc.text[cite["start"]:cite["end"]] == cite["quote"] == result["text"]
            and cite["source_url"] == doc.source_url)


def audit_links(graph, path):
    definition = json.loads(Path(path).read_text(encoding="utf-8"))
    lookup = {p.id: i for i, p in enumerate(graph.passages)}
    cases = []
    for row in definition["cases"]:
        a, b = lookup[row["a"]], lookup[row["b"]]
        common = graph.by_passage[a] & graph.by_passage[b]
        predicted = bool(common)
        cases.append({**row, "predicted_link": predicted, "correct": predicted == row["expected_link"],
                      "shared_entities": [graph.entities[e]["canonical"] for e in sorted(common)]})
    tp = sum(c["predicted_link"] and c["expected_link"] for c in cases)
    fp = sum(c["predicted_link"] and not c["expected_link"] for c in cases)
    fn = sum(not c["predicted_link"] and c["expected_link"] for c in cases)
    negatives = sum(not c["expected_link"] for c in cases)
    return {"scope": definition["description"], "cases": cases, "true_positive": tp,
            "false_positive": fp, "false_negative": fn,
            "precision_on_audited_pairs": tp / (tp + fp) if tp + fp else None,
            "recall_on_audited_pairs": tp / (tp + fn) if tp + fn else None,
            "false_link_rate_on_negative_pairs": fp / negatives if negatives else None}


def evaluate(engine, questions_path, audit_path, out, k=5):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    qbytes = Path(questions_path).read_bytes()
    questions = [json.loads(line) for line in qbytes.decode().splitlines() if line.strip()]
    if len({q["id"] for q in questions}) != len(questions):
        raise ValueError("Duplicate question IDs")
    valid_ids = {p.id for p in engine.passages}
    for q in questions:
        if not set(q["relevant_passages"]) <= valid_ids:
            raise ValueError(f"Unknown gold passage in {q['id']}")
        if bool(q["required_evidence_groups"]) != q["answerable"]:
            raise ValueError(f"Invalid answerability labels in {q['id']}")
    predictions, rows = [], []
    docs = {d.id: d for d in engine.documents}
    for method in ("bm25", "semantic", "hybrid", "graph"):
        for q in questions:
            response = engine.search(q["query"], method=method, top_k=k)
            ids = [r["id"] for r in response["results"]]
            metrics = retrieval_metrics(ids, q["relevant_passages"], q["required_evidence_groups"], k)
            citations = [citation_valid(r, docs) for r in response["results"]]
            row = {"question_id": q["id"], "category": q["category"], "method": method,
                   "answerable": q["answerable"], **metrics, "abstained": response["abstained"],
                   "forbidden_hits": len(set(ids) & set(q.get("forbidden_passages", []))),
                   "valid_citations": sum(citations), "returned_citations": len(citations),
                   "latency_ms": response["latency_ms"]}
            rows.append(row)
            predictions.append({"question_id": q["id"], "expected": q, "metrics": row, **response})
    metrics_names = ["precision_at_k", "recall_at_k", "mrr_at_k", "ndcg_at_k", "evidence_group_coverage", "all_evidence_groups"]
    aggregate, categories, origins = {}, {}, {}
    for method in ("bm25", "semantic", "hybrid", "graph"):
        method_rows = [r for r in rows if r["method"] == method]
        answerable = [r for r in method_rows if r["answerable"]]
        unanswerable = [r for r in method_rows if not r["answerable"]]
        aggregate[method] = {key: statistics.mean(r[key] for r in answerable) if answerable else None for key in metrics_names}
        total_cites = sum(r["returned_citations"] for r in method_rows)
        aggregate[method].update({"answerable_questions": len(answerable), "unanswerable_questions": len(unanswerable),
                                 "abstention_recall": statistics.mean(r["abstained"] for r in unanswerable) if unanswerable else None,
                                 "false_abstention_rate": statistics.mean(r["abstained"] for r in answerable) if answerable else None,
                                 "citation_integrity": sum(r["valid_citations"] for r in method_rows) / total_cites if total_cites else None,
                                 "forbidden_hits": sum(r["forbidden_hits"] for r in method_rows),
                                 "median_latency_ms": statistics.median(r["latency_ms"] for r in method_rows),
                                 "p95_latency_ms": float(np.percentile([r["latency_ms"] for r in method_rows], 95))})
        categories[method] = {}
        origins[method] = {}
        for origin in ("source_derived_note", "synthetic_fixture"):
            ids_for_origin = {q["id"] for q in questions if q["answerable"] and
                              all(docs[pid.rsplit(":p", 1)[0]].source_type == origin for pid in q["relevant_passages"])}
            subset = [r for r in answerable if r["question_id"] in ids_for_origin]
            if subset:
                origins[method][origin] = {"questions": len(subset), **{key: statistics.mean(r[key] for r in subset) for key in metrics_names}}
        for category in sorted({r["category"] for r in answerable}):
            subset = [r for r in answerable if r["category"] == category]
            categories[method][category] = {key: statistics.mean(r[key] for r in subset) for key in metrics_names}
    audit = audit_links(engine.graph, audit_path)
    summary = {"created_utc": datetime.now(timezone.utc).isoformat(), "benchmark": "development smoke benchmark, not held-out",
               "k": k, "question_count": len(questions), "questions_sha256": sha256(qbytes).hexdigest(),
               "index": engine.metadata, "runtime": {"python": sys.version, "numpy": np.__version__, "platform": platform.platform()},
               "metrics": aggregate, "by_category": categories, "by_evidence_origin": origins, "link_audit": audit}
    (out / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out / "predictions.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in predictions), encoding="utf-8")
    with (out / "per_question.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "graph.json").write_text(json.dumps(engine.graph.export(), indent=2), encoding="utf-8")
    (out / "story_bundles.json").write_text(json.dumps(engine.graph.stories(), indent=2), encoding="utf-8")
    write_report(summary, predictions, out / "RESULTS.md")
    return summary


def write_report(summary, predictions, path):
    lines = ["# Measured development results", "", f"Run: {summary['created_utc']}", "",
             f"{summary['index']['document_count']} documents; {summary['index']['passage_count']} passages; {summary['question_count']} questions; k={summary['k']}.",
             "", "The corpus contains original short notes derived from public primary sources plus separately labeled fictional stress cases. These are not full source documents. This is a development benchmark authored alongside the prototype, not a held-out generalization test.", "",
             "## Retrieval on answerable questions", "",
             "| Method | Precision@k | Recall@k | MRR@k | nDCG@k | Evidence groups covered | All groups retrieved | Median ms |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for method, m in summary["metrics"].items():
        lines.append(f"| {method} | " + " | ".join(f"{m[x]:.3f}" for x in ["precision_at_k", "recall_at_k", "mrr_at_k", "ndcg_at_k", "evidence_group_coverage", "all_evidence_groups", "median_latency_ms"]) + " |")
    lines += ["", "Semantic means corpus-trained TF-IDF + truncated SVD when backend=lsi. It is not a pretrained language model. Hybrid fuses BM25 and semantic results; graph adds bounded shared-entity traversal to hybrid. A graph edge does not establish causation or agreement.",
              "", "## By question category", "", "| Method | Category | Recall@k | All evidence groups |", "|---|---|---:|---:|"]
    for method, groups in summary["by_category"].items():
        for category, m in groups.items():
            lines.append(f"| {method} | {category} | {m['recall_at_k']:.3f} | {m['all_evidence_groups']:.3f} |")
    lines += ["", "## Public-source notes versus synthetic fixtures", "", "| Method | Evidence origin | Questions | Recall@k | All groups |", "|---|---|---:|---:|---:|"]
    for method, groups in summary["by_evidence_origin"].items():
        for origin, m in groups.items():
            lines.append(f"| {method} | {origin} | {m['questions']} | {m['recall_at_k']:.3f} | {m['all_evidence_groups']:.3f} |")
    lines += ["", "## Unsupported questions and citations", "", "| Method | Abstention recall | False abstention rate | Citation integrity | Forbidden hits |", "|---|---:|---:|---:|---:|"]
    for method, m in summary["metrics"].items():
        lines.append(f"| {method} | {m['abstention_recall']:.3f} | {m['false_abstention_rate']:.3f} | {m['citation_integrity']:.3f} | {m['forbidden_hits']} |")
    lines += ["", "Abstention recall is the fraction of unanswerable questions flagged as insufficient evidence. The gate uses lexical evidence and 25% query-term coverage; it cannot reliably recognize a missing attribute or a false premise. Citation integrity checks exact offsets, text, and source URLs only. It does not measure claim entailment or factual correctness. No generated answer was evaluated.",
              "", "## Audited graph connections", "", "| Pair | Expected | Predicted | Correct |", "|---|---|---|---|"]
    for case in summary["link_audit"]["cases"]:
        lines.append(f"| {case['id']}: {case['a']} / {case['b']} | {case['expected_link']} | {case['predicted_link']} | {case['correct']} |")
    lines += ["", "These hand-selected pairs diagnose entity matching. They are not a random sample of all graph edges, so audited precision is not overall graph precision. Case reasons and actual shared entities are in metrics.json.",
              "", "## Graph gains and regressions", ""]
    lookup = {(p["question_id"], p["method"]): p for p in predictions}
    changes = []
    for (qid, method), p in lookup.items():
        if method != "graph" or not p["expected"]["answerable"]:
            continue
        baseline = lookup[(qid, "hybrid")]
        delta = p["metrics"]["recall_at_k"] - baseline["metrics"]["recall_at_k"]
        if abs(delta) > 1e-9:
            changes.append(f"- {qid}: recall@k changed by {delta:+.3f} versus hybrid. Graph retrieved: {', '.join(r['id'] for r in p['results'])}.")
    lines += changes or ["No recall@k change versus hybrid on these questions."]
    lines += ["", "## Cost and reproducibility", "", f"Measured indexing time: {summary['index']['index_seconds']:.6f} seconds.",
              "", "Paid API calls: 0. API charges: $0. LLM input/output tokens: 0. Hardware, electricity, model download bandwidth, and labor are excluded. Timings are one small warm-process run and are not a production capacity estimate.",
              "", f"Corpus SHA-256: `{summary['index']['corpus_sha256']}`", "", f"Questions SHA-256: `{summary['questions_sha256']}`", "",
              "Reproduce with `python -m indexing_workflow evaluate --out reports/reproduced`. Compare rankings/metrics, allowing runtime and floating-point differences. Gold labels are never passed to indexing or search.", "",
              "## Scope and next experiments", "", "- The offline graph uses surface forms and explicit acronym expansions. Generic names can merge incorrectly; implicit names, pronouns, and event identity can be missed.",
              "- Corpus namespaces prevent cross-domain homonym collisions, but also block potentially useful cross-domain entity links.",
              "- LSI cannot learn meanings absent from this tiny corpus. Run the optional pretrained encoder and evidence-validated LLM extraction before judging production semantic retrieval.",
              "- Add a separately authored held-out question set and full documents; report public-source and synthetic results separately.",
              "- Evaluate claim support and contradiction handling with human judgments. Preserving conflicting passages alone does not resolve a contradiction.",
              "- Dense matrices and graph materialization are small-corpus implementations. Larger deployments need sparse/ANN indexes, background ingestion, access filtering, and incremental invalidation.", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")
