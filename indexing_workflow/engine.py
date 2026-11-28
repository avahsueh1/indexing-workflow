from __future__ import annotations

from dataclasses import asdict
import json
import os
from pathlib import Path
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

from .data import make_passages, corpus_hash, read_documents
from .graph import EvidenceGraph
from .retrieval import BM25, LSI, SparseLSI, Neural, ranked, rrf, tokens


class Engine:
    def __init__(self, documents, semantic="lsi", model=None, revision=None, max_words=160):
        start = time.perf_counter()
        self.documents = documents
        self.passages = make_passages(documents, max_words)
        texts = [p.text for p in self.passages]
        chunk_seconds = time.perf_counter() - start
        stage = time.perf_counter()
        self.bm25 = BM25(texts)
        lexical_seconds = time.perf_counter() - stage
        self.semantic_name = semantic
        stage = time.perf_counter()
        if semantic == "lsi":
            self.semantic = LSI(texts)
        elif semantic == "sparse_lsi":
            self.semantic = SparseLSI(texts)
        elif semantic == "neural":
            self.semantic = Neural(texts, model or "sentence-transformers/all-MiniLM-L6-v2", revision)
        else:
            raise ValueError("semantic must be lsi, sparse_lsi or neural")
        semantic_seconds = time.perf_counter() - stage
        stage = time.perf_counter()
        self.graph = EvidenceGraph(self.passages)
        graph_seconds = time.perf_counter() - stage
        self.metadata = {"corpus_sha256": corpus_hash(documents), "document_count": len(documents),
                         "passage_count": len(self.passages), "semantic_backend": semantic,
                         "embedding_model": (model or "sentence-transformers/all-MiniLM-L6-v2") if semantic == "neural" else ("TF-IDF + randomized SVD (64 dimensions; seed 42)" if semantic == "sparse_lsi" else "TF-IDF + truncated SVD (16 dimensions)"),
                         "model_revision": revision, "max_words": max_words,
                         "index_seconds": time.perf_counter() - start, "paid_api_calls": 0,
                         "stage_seconds": {"chunking": chunk_seconds, "bm25": lexical_seconds,
                                           "semantic": semantic_seconds, "graph": graph_seconds},
                         "api_cost_usd": 0, "llm_input_tokens": 0, "llm_output_tokens": 0,
                         "cost_scope": "No paid APIs used; excludes hardware, electricity, and labor."}

    def save(self, directory, include_graph_links=True):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "documents.jsonl").write_text("".join(json.dumps(asdict(d), ensure_ascii=False) + "\n" for d in self.documents), encoding="utf-8")
        state = {"schema_version": 1, "metadata": self.metadata}
        if self.semantic_name in {"lsi", "sparse_lsi"}:
            state["vocab"] = self.semantic.vocab
            np.savez_compressed(directory / "vectors.npz", idf=self.semantic.idf,
                                components=self.semantic.components, vectors=self.semantic.vectors)
        else:
            np.savez_compressed(directory / "vectors.npz", vectors=self.semantic.vectors)
        (directory / "state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        (directory / "graph.json").write_text(json.dumps(self.graph.export(include_graph_links), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, directory):
        directory = Path(directory)
        state = json.loads((directory / "state.json").read_text(encoding="utf-8"))
        if state.get("schema_version") != 1:
            raise ValueError("Unsupported index schema")
        obj = cls.__new__(cls)
        obj.metadata = state["metadata"]
        obj.documents = read_documents(directory / "documents.jsonl")
        if corpus_hash(obj.documents) != obj.metadata["corpus_sha256"]:
            raise ValueError("Saved documents do not match the index fingerprint; rebuild the index")
        obj.passages = make_passages(obj.documents, obj.metadata["max_words"])
        obj.bm25 = BM25([p.text for p in obj.passages])
        obj.graph = EvidenceGraph(obj.passages)
        obj.semantic_name = obj.metadata["semantic_backend"]
        with np.load(directory / "vectors.npz", allow_pickle=False) as arrays:
            if obj.semantic_name in {"lsi", "sparse_lsi"}:
                backend = SparseLSI if obj.semantic_name == "sparse_lsi" else LSI
                obj.semantic = backend.__new__(backend)
                obj.semantic.vocab = state["vocab"]
                obj.semantic.idf = arrays["idf"].copy()
                obj.semantic.components = arrays["components"].copy()
            else:
                from sentence_transformers import SentenceTransformer
                obj.semantic = Neural.__new__(Neural)
                obj.semantic.model = SentenceTransformer(obj.metadata["embedding_model"], revision=obj.metadata["model_revision"])
            obj.semantic.vectors = arrays["vectors"].copy()
        if obj.semantic.vectors.shape[0] != len(obj.passages):
            raise ValueError("Vector count does not match passages")
        return obj

    def search(self, query, method="hybrid", top_k=5, corpus=None):
        if top_k < 1:
            raise ValueError("top_k must be positive")
        if method not in {"bm25", "semantic", "hybrid", "graph"}:
            raise ValueError("Unknown search method")
        start = time.perf_counter()
        allowed = {i for i, p in enumerate(self.passages) if corpus is None or p.corpus == corpus}
        lexical = [(i, score) for i, score in ranked(self.bm25.scores(query)) if i in allowed]
        dense = [(i, score) for i, score in ranked(self.semantic.scores(query)) if i in allowed] if method != "bm25" else []
        hybrid = rrf(lexical[:30], dense[:30]) if method in {"hybrid", "graph"} else []
        paths = {}
        if method == "bm25":
            hits = lexical
        elif method == "semantic":
            hits = dense
        elif method == "hybrid":
            hits = hybrid
        else:
            expanded, paths = self.graph.expand(hybrid, hops=1)
            expanded = [(i, s) for i, s in expanded if i in allowed]
            hits = rrf(hybrid[:30], expanded)
        qtokens = set(tokens(query))
        selected = hits[:top_k]
        evidence_tokens = set(t for i, _ in selected[:3] for t in tokens(self.passages[i].text))
        coverage = len(qtokens & evidence_tokens) / len(qtokens) if qtokens else 0
        # Predeclared weak evidence gate, not an answerability classifier.
        abstain = not lexical or coverage < .25 or not selected
        results = []
        for i, score in selected:
            p = self.passages[i]
            results.append({**asdict(p), "score": float(score), "graph_path": paths.get(i),
                            "citation": {"passage_id": p.id, "document_id": p.document_id,
                                         "start": p.start, "end": p.end, "quote": p.text,
                                         "source_url": p.source_url}})
        return {"query": query, "method": method, "semantic_backend": self.semantic_name,
                "status": "insufficient_evidence" if abstain else "candidate_evidence",
                "abstained": abstain, "query_token_coverage": coverage,
                "latency_ms": 1000 * (time.perf_counter() - start), "results": results,
                "warning": "Candidates are not a verified answer. Links show shared mentions, not causality."}
