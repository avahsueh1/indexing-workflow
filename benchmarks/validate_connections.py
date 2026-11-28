"""Validate saved connection results from raw sources without loading neural models."""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
import math
from pathlib import Path
import statistics
import subprocess
from indexing_workflow.benchmarks import read_json, read_jsonl, write_json
from indexing_workflow.data import corpus_hash, read_documents
from indexing_workflow.neural_benchmark import prepare, corpus, questions

FROZEN = "695b5d06e0f35737acc2c21c318e8adbd09b0317"

def close(actual, expected):
    if expected is None:
        assert actual is None, (actual, expected)
    elif isinstance(expected, (int, float)):
        assert isinstance(actual, (int, float)) and math.isfinite(actual)
        assert math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-10), (actual, expected)
    else:
        assert actual == expected, (actual, expected)

def average(rows, key):
    values = [row[key] for row in rows if row[key] is not None]
    return statistics.mean(values) if values else None

def records(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]

def provenance(summary, config):
    assert summary["source_commit"] == FROZEN
    assert summary["config"] == config
    assert summary["config_sha256"] == sha256(Path("benchmarks/connection_run.json").read_bytes()).hexdigest()
    assert summary["api_calls"] == summary["api_usd"] == 0
    assert set(summary["index"]["files"]) <= {"documents.json", "passages.json", "vectors.npy"}

def coverage(ids, required, k):
    wanted, found = set(required), set()
    if not wanted:
        return dict.fromkeys(("document_recall", "all_gold_documents", "unique_gold_precision", "novel_document_ndcg"))
    score = 0.0
    for rank, identifier in enumerate(ids[:k], 1):
        if identifier in wanted and identifier not in found:
            score += 1 / math.log2(rank + 1)
        found.add(identifier)
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(k, len(wanted)) + 1))
    return {"document_recall": len(found & wanted)/len(wanted), "all_gold_documents": int(wanted <= found),
            "unique_gold_precision": len(found & wanted)/k, "novel_document_ndcg": score/ideal}

def diversity(name, config):
    root = Path("reports/connections/diversity") / name
    summary = read_json(root / "metrics.json")
    provenance(summary, config)
    source = prepare(name, "data/raw", read_json("benchmarks/neural_run.json"))
    assert summary["source"] == source
    docs = corpus(name, "data/raw")
    lookup = {d.id: d for d in docs}
    qs = questions(name, "data/raw", docs)
    qmap = {q["id"]: q for q in qs}
    assert len(docs) == summary["index"]["document_count"] == source["expected_documents"]
    assert len(qs) == summary["questions"] == source["expected_queries"]
    assert corpus_hash(docs) == summary["index"]["corpus_sha256"]
    predictions = records(root / "predictions.jsonl.gz")
    rows = records(root / "per_question.jsonl.gz")
    expected_keys = {(q["id"], method, cap) for q in qs for method in ("bm25", "hybrid") for cap in ("none", "2", "1")}
    assert len(predictions) == len(expected_keys) == summary["rankings"]
    assert {(p["question_id"], p["method"], p["cap"]) for p in predictions} == expected_keys
    assert len(rows) == 2 * len(predictions) == summary["metric_rows"]
    row_map = {(r["question_id"], r["method"], r["cap"], r["k"]): r for r in rows}
    assert len(row_map) == len(rows)
    passage_offsets, hits = {}, 0
    for pred in predictions:
        result = pred["results"]
        assert len(result) <= 10
        assert len({h["passage_id"] for h in result}) == len(result)
        counts = Counter(h["document_id"] for h in result)
        if pred["cap"] != "none":
            assert max(counts.values(), default=0) <= int(pred["cap"])
        previous = float("inf")
        for h in result:
            d = lookup[h["document_id"]]
            assert 0 <= h["start"] < h["end"] <= len(d.text)
            assert d.text[h["start"]:h["end"]].strip()
            assert math.isfinite(h["score"]) and h["score"] <= previous + 1e-10
            previous = h["score"]
            position = (h["document_id"], h["start"], h["end"])
            assert passage_offsets.setdefault(h["passage_id"], position) == position
            hits += 1
        ids = [h["document_id"] for h in result]
        q = qmap[pred["question_id"]]
        for k in (5, 10):
            row = row_map[(q["id"], pred["method"], pred["cap"], k)]
            assert row["answerable"] == q["answerable"]
            for key, value in {**coverage(ids, q["relevant_documents"], k),
                               "returned": len(ids[:k]), "distinct_documents": len(set(ids[:k]))}.items():
                close(row[key], value)
    for method in ("bm25", "hybrid"):
        for cap in ("none", "2", "1"):
            for k in (5, 10):
                selected = [r for r in rows if r["method"] == method and r["cap"] == cap and r["k"] == k and r["answerable"]]
                for field, value in summary["metrics"][method][cap][str(k)].items():
                    close(value, average(selected, field))
                if cap != "none":
                    for field in ("document_recall", "all_gold_documents"):
                        delta = [r[field] - row_map[(r["question_id"], method, "none", k)][field] for r in selected]
                        comparison = summary["comparisons"][method][cap][str(k)][field]
                        close(comparison["mean_delta"], statistics.mean(delta))
                        for sign, count in (("wins", sum(v > 0 for v in delta)), ("losses", sum(v < 0 for v in delta)), ("ties", sum(v == 0 for v in delta))):
                            assert comparison[sign] == count
    return {"documents":len(docs),"queries":len(qs),"rankings":len(predictions),"metric_rows":len(rows),"retrieved_hits_checked":hits}

def nli_decision(scores, threshold):
    if scores["assessment"] != "model_scored":
        return "insufficient_evidence"
    values = [scores[k] for k in ("entailment", "contradiction", "neutral")]
    assert all(math.isfinite(v) and 0 <= v <= 1 for v in values)
    assert abs(sum(values) - 1) < 1e-5
    if scores["entailment"] >= threshold:
        return "supported"
    if scores["contradiction"] >= threshold:
        return "refuted"
    return "insufficient_evidence"

def fresh(config):
    root = Path("reports/connections/fresh")
    summary = read_json(root / "metrics.json")
    provenance(summary, config)
    docs = {d.id:d for d in read_documents("data/connections/documents.jsonl")}
    qs = {q["id"]:q for q in read_jsonl("benchmarks/connections/questions.jsonl")}
    assert summary["documents_sha256"] == sha256(Path("data/connections/documents.jsonl").read_bytes()).hexdigest()
    assert summary["labels_sha256"] == sha256(Path("benchmarks/connections/questions.jsonl").read_bytes()).hexdigest()
    assert corpus_hash(list(docs.values())) == summary["index"]["corpus_sha256"]
    assert len(docs) == 66 and len(qs) == 50
    assert {q["group"] for q in qs.values() if q["split"]=="development"}.isdisjoint({q["group"] for q in qs.values() if q["split"]=="heldout"})
    predictions = records(root / "predictions.jsonl.gz")
    scores = read_json(root / "case_metrics.json")
    score_map = {(s["question_id"], s["cap"]):s for s in scores}
    expected = {(qid,cap) for qid in qs for cap in ("none","2","1")}
    assert {(p["question_id"],p["cap"]) for p in predictions} == expected
    assert len(predictions) == len(scores) == len(expected) == summary["query_variants"]
    assert len(score_map) == len(scores)
    citation_count = connection_count = 0
    accepted_sample = {}
    for pred in predictions:
        q, response = qs[pred["question_id"]], pred["response"]
        score = score_map[(q["id"], pred["cap"])]
        assert response["query"] == q["query"] and response["claim"] == q["claim"]
        assert pred["split"] == q["split"] == score["split"]
        assert response["question_answerability"] == "not_assessed"
        hits = response["retrieved"]
        assert len(hits) <= 10
        assert [h["rank"] for h in hits] == list(range(1, len(hits)+1))
        hit_map = {h["citation"]["passage_id"]:h for h in hits}
        assert len(hit_map) == len(hits)
        ids, assessed, decisions = [], set(), set()
        for h in hits:
            c = h["citation"]
            d = docs[c["document_id"]]
            assert 0 <= c["start"] <= c["end"] <= len(d.text)
            assert c["text"] == d.text[c["start"]:c["end"]]
            assert c["sha256"] == sha256(c["text"].encode()).hexdigest()
            assert (c["title"],c["url"],c["published"],c["source_type"]) == (d.title,d.source_url,d.published,d.source_type)
            decision = nli_decision(h["claim_assessment"]["scores"], config["nli_threshold"])
            assert h["claim_assessment"]["decision"] == decision
            decisions.add(decision)
            ids.append(d.id)
            if decision in {"supported","refuted"}:
                assessed.add(d.id)
            citation_count += 1
        if pred["cap"] != "none":
            assert max(Counter(ids).values(),default=0) <= int(pred["cap"])
        status = "conflicting" if {"supported","refuted"} <= decisions else "supported" if "supported" in decisions else "refuted" if "refuted" in decisions else "insufficient_evidence"
        assert response["claim_status"] == status
        accepted, correct, pair_ids = [], [], set()
        required = set(q["required_documents"])
        for connection in response["connections"]:
            sides = [connection["left"],connection["right"]]
            for c in sides:
                assert c == hit_map[c["passage_id"]]["citation"]
            pair = frozenset(c["document_id"] for c in sides)
            assert len(pair) == 2 and pair not in pair_ids
            pair_ids.add(pair)
            assert docs[sides[0]["document_id"]].corpus == docs[sides[1]["document_id"]].corpus
            assert connection["same_event_established"] is False
            assert connection["independent_sources_established"] is False
            if connection["assessment"] == "model_supported_candidate":
                decisive = {hit_map[c["passage_id"]]["claim_assessment"]["decision"] for c in sides}
                relation = "corroboration" if decisive=={"supported"} else "joint_refutation" if decisive=={"refuted"} else "conflicting_accounts" if decisive=={"supported","refuted"} else None
                assert connection["relation"] == relation
                accepted.append(connection)
                if pair == required and relation == q["gold_connection"]:
                    correct.append(connection)
                if pred["cap"] == "2":
                    accepted_sample[(q["id"],connection["id"])] = connection
            connection_count += 1
        recomputed = {"gold":q["gold_decision"],"prediction":status,"correct_decision":status==q["gold_decision"],
                      "nli_declined":status=="insufficient_evidence","accepted_connections":len(accepted),"correct_connections":len(correct),
                      "has_correct_connection":bool(correct) if q["gold_connection"] else None,
                      "gold_document_recall_at_10":len(required & set(ids))/len(required) if required else None,
                      "all_required_documents":required <= set(ids) if required else None,
                      "all_required_documents_model_assessed":required <= assessed if required else None}
        for field,value in recomputed.items():
            close(score[field],value)
    for split in ("development","heldout","public_check"):
        for cap in ("none","2","1"):
            selected = [s for s in scores if s["split"]==split and s["cap"]==cap]
            nulls = [s for s in selected if s["gold"]=="insufficient_evidence"]
            decisive = [s for s in selected if s["gold"]!="insufficient_evidence"]
            emitted = sum(s["accepted_connections"] for s in selected)
            expected_metrics = {"cases":len(selected),"decision_accuracy":average(selected,"correct_decision"),
                                "nli_unsupported_recall":average(nulls,"nli_declined"),"nli_false_decline":average(decisive,"nli_declined"),
                                "legacy_unsupported_recall":average(nulls,"legacy_declined"),"legacy_false_decline":average(decisive,"legacy_declined"),
                                "connection_recall":average(selected,"has_correct_connection"),
                                "connection_precision":sum(s["correct_connections"] for s in selected)/emitted if emitted else None,
                                "accepted_connections":emitted,"correct_connections":sum(s["correct_connections"] for s in selected),
                                "confusion":dict(Counter(s["gold"]+" -> "+s["prediction"] for s in selected))}
            for field in ("gold_document_recall_at_10","all_required_documents","all_required_documents_model_assessed"):
                expected_metrics[field] = average(selected,field)
            for field,value in expected_metrics.items():
                close(summary["metrics"][split][cap][field],value)
    audit = read_json(root / "audit_candidates.json")
    assert len(audit) == 25
    for a in audit:
        c = a["connection"]
        assert c == accepted_sample[(a["question_id"],c["id"])]
        q = qs[a["question_id"]]
        correct = {c["left"]["document_id"],c["right"]["document_id"]}==set(q["required_documents"]) and c["relation"]==q["gold_connection"]
        assert a["label_correct"] == correct
    return {"documents":len(docs),"cases":len(qs),"query_variants":len(predictions),"citations_checked":citation_count,
            "connections_checked":connection_count,"review_candidates":len(audit)}

def main():
    config = read_json("benchmarks/connection_run.json")
    result = {"frozen_source_commit":FROZEN,
              "validator_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
              "diversity":{name:diversity(name,config) for name in config["datasets"]},
              "fresh":fresh(config),
              "checks":["Pinned source downloads and document counts", "Exact question/method/cap coverage",
                        "Duplicate and document limits", "Finite scores and stable passage offsets",
                        "Recomputed per-query retrieval metrics and aggregates", "Paired mean deltas and win/tie/loss counts",
                        "Fresh exact citation text, offsets and hashes", "Fresh model-score decisions and claim/connection aggregates",
                        "Audit membership and label consistency"],
              "limits":"No model rerun, independent human semantic judgment, bootstrap resampling recheck, or replay of the legacy lexical gate. Diversity traces store offsets but no quote hashes; fresh traces verify full quote bytes."}
    write_json("reports/connections/VALIDATION.json",result)
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    main()
