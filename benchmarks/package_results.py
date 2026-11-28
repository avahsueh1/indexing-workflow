"""Package prediction traces for Git without duplicating source articles."""
import gzip
import json
from pathlib import Path

for name in ("multihop", "scifact"):
    directory = Path("reports/benchmarks") / name
    data = (directory / "predictions.jsonl").read_bytes()
    expected = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))["question_count"] * 4
    assert len(data.splitlines()) == expected, f"Incomplete predictions for {name}"
    compressed = gzip.compress(data, compresslevel=9, mtime=0)
    assert gzip.decompress(compressed) == data
    (directory / "predictions.jsonl.gz").write_bytes(compressed)
    print(f"{name}: {expected} predictions; {len(data)} -> {len(compressed)} bytes")
