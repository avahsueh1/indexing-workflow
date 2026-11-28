from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import read_documents
from .engine import Engine
from .evaluation import evaluate


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect and compare evidence-first document retrieval")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("index", "evaluate"):
        p = sub.add_parser(name)
        p.add_argument("--input", default="data/corpus.jsonl")
        p.add_argument("--semantic", choices=["lsi", "sparse_lsi", "neural"], default="lsi")
        p.add_argument("--model", default=None)
        p.add_argument("--revision", default=None)
        p.add_argument("--out", default="artifacts/index" if name == "index" else "reports/latest")
        if name == "evaluate":
            p.add_argument("--questions", default="data/questions.jsonl")
            p.add_argument("--link-audit", default="data/link_audit.json")
            p.add_argument("--top-k", type=int, default=5)
    query = sub.add_parser("query")
    query.add_argument("question")
    query.add_argument("--index", default="artifacts/index")
    query.add_argument("--method", choices=["bm25", "semantic", "hybrid", "graph"], default="hybrid")
    query.add_argument("--corpus")
    query.add_argument("--top-k", type=int, default=5)
    story = sub.add_parser("stories")
    story.add_argument("--index", default="artifacts/index")
    args = parser.parse_args(argv)
    try:
        if args.command in {"index", "evaluate"}:
            engine = Engine(read_documents(args.input), semantic=args.semantic, model=args.model, revision=args.revision)
            if args.command == "index":
                engine.save(args.out, include_graph_links=len(engine.passages) <= 1000)
                output = engine.metadata
            else:
                result = evaluate(engine, args.questions, args.link_audit, args.out, args.top_k)
                output = {"report": str(Path(args.out) / "RESULTS.md"), "metrics": result["metrics"]}
        else:
            engine = Engine.load(args.index)
            output = engine.graph.stories() if args.command == "stories" else engine.search(args.question, args.method, args.top_k, args.corpus)
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
