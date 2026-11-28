"""Check saved rankings against per-query scores and aggregate reports."""
import csv
import gzip
import json
from pathlib import Path
import statistics

from indexing_workflow.benchmarks import coverage_metrics

for name in ("multihop", "scifact"):
    directory = Path("reports/benchmarks") / name
    metrics = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    questions = json.loads((Path("artifacts/benchmarks") / name / "evaluation_questions.json").read_text(encoding="utf-8"))
    gold = {q["id"]: q for q in questions}
    with (directory / "per_question.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lookup = {(r["question_id"], r["method"], int(r["k"])): r for r in rows}
    assert len(rows) == len(lookup) == len(questions) * 4 * 2
    seen = set()
    with gzip.open(directory / "predictions.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            prediction = json.loads(line)
            key = (prediction["question_id"], prediction["method"])
            assert key not in seen
            seen.add(key)
            results = prediction["results"]
            assert len({r["passage_id"] for r in results}) == len(results) <= 10
            ids = [r["document_id"] for r in results]
            q = gold[key[0]]
            for k in (5, 10):
                expected = coverage_metrics(ids, q["relevant_documents"], k)
                actual = lookup[(*key, k)]
                assert (actual["abstained"] == "True") == prediction["abstained"]
                for metric, value in expected.items():
                    if value is None:
                        assert actual[metric] == ""
                    else:
                        assert abs(float(actual[metric]) - value) < 1e-12
            if q["answerable"]:
                assert float(lookup[(*key, 5)]["document_recall"]) <= float(lookup[(*key, 10)]["document_recall"])
    assert len(seen) == len(questions) * 4
    for method in ("bm25", "semantic", "hybrid", "graph"):
        for k in (5, 10):
            subset = [r for r in rows if r["method"] == method and int(r["k"]) == k and r["answerable"] == "True"]
            for metric in ("document_recall", "all_gold_documents", "unique_gold_precision", "novel_document_ndcg"):
                recomputed = statistics.mean(float(r[metric]) for r in subset)
                assert abs(recomputed - metrics["metrics"][method][str(k)][metric]) < 1e-12
    print(f"{name}: verified {len(seen)} rankings, {len(rows)} metric rows and aggregate retrieval scores")
