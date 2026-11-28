"""Document-only retrieval for the connection demo and controlled diversity runs."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import time
import numpy as np
from .chunking import packed_passages
from .data import Document, Passage, corpus_hash
from .retrieval import BM25, ranked, rrf
from .diversity import diversify

def load_encoder(config):
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(2)
    return SentenceTransformer(config["encoder"], revision=config["encoder_revision"], device="cpu", trust_remote_code=False)

class ConnectionIndex:
    def __init__(self, documents, config, encoder=None):
        if not documents or len({d.id for d in documents}) != len(documents):
            raise ValueError("Nonempty documents with unique IDs required")
        self.documents, self.config, self.encoder = documents, config, encoder
        count = (lambda s: len(encoder.tokenizer.encode(s, add_special_tokens=True, truncation=False))) if encoder else None
        start = time.perf_counter()
        self.passages = packed_passages(documents, config["max_words"], count, config["max_encoder_tokens"])
        self.bm25 = BM25([p.text for p in self.passages])
        self.vectors = None
        self.bm25_index_seconds = time.perf_counter() - start
        if encoder:
            self.vectors = np.asarray(encoder.encode([p.text for p in self.passages], batch_size=64, normalize_embeddings=True, show_progress_bar=True), dtype=np.float32)
        self.index_seconds = time.perf_counter() - start

    def encode_queries(self, queries):
        if self.encoder is None:
            raise ValueError("Hybrid needs an index built with --hybrid")
        return self.encoder.encode([self.config["query_prefix"] + q for q in queries], batch_size=64, normalize_embeddings=True, show_progress_bar=False)

    def ranking(self, query, method="bm25", vector=None):
        depth = self.config["candidate_depth"]
        lexical = ranked(self.bm25.scores(query), depth)
        if method == "bm25":
            return lexical
        if method != "hybrid" or self.vectors is None:
            raise ValueError("Choose bm25, or build a hybrid index first")
        vector = self.encode_queries([query])[0] if vector is None else vector
        scores = self.vectors @ vector
        dense = [(int(i), float(scores[i])) for i in np.argsort(-scores, kind="stable")[:depth]]
        return rrf(lexical, dense, k=self.config["rrf_k"])[:depth]

    def search(self, query, method="bm25", top_k=10, max_per_document=2, vector=None):
        return diversify(self.ranking(query, method, vector), self.passages, top_k, max_per_document)

    def save(self, directory):
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        for name, values in (("documents.json", self.documents), ("passages.json", self.passages)):
            (root/name).write_text(json.dumps([asdict(v) for v in values], ensure_ascii=False), encoding="utf-8")
        names = ["documents.json", "passages.json"]
        if self.vectors is not None:
            np.save(root/"vectors.npy", self.vectors, allow_pickle=False)
            names.append("vectors.npy")
        meta = {"schema": 1, "config": self.config, "corpus_sha256": corpus_hash(self.documents), "hybrid": self.vectors is not None,
                "document_count": len(self.documents), "passage_count": len(self.passages),
                "index_seconds": self.index_seconds, "bm25_index_seconds": self.bm25_index_seconds,
                "files": {name: sha256((root/name).read_bytes()).hexdigest() for name in names}}
        (root/"metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta

    @classmethod
    def load(cls, directory, need_hybrid=False):
        root = Path(directory)
        meta = json.loads((root/"metadata.json").read_text(encoding="utf-8"))
        if meta.get("schema") != 1:
            raise ValueError("Unsupported index schema")
        expected = {"documents.json", "passages.json"} | ({"vectors.npy"} if meta["hybrid"] else set())
        if set(meta["files"]) != expected:
            raise ValueError("Invalid index file manifest")
        for name, digest in meta["files"].items():
            if sha256((root/name).read_bytes()).hexdigest() != digest:
                raise ValueError("Index file hash mismatch: " + name)
        obj = cls.__new__(cls)
        obj.config = meta["config"]
        obj.documents = [Document(**d) for d in json.loads((root/"documents.json").read_text(encoding="utf-8"))]
        obj.passages = [Passage(**p) for p in json.loads((root/"passages.json").read_text(encoding="utf-8"))]
        if corpus_hash(obj.documents) != meta["corpus_sha256"]:
            raise ValueError("Document fingerprint mismatch")
        docs = {d.id: d for d in obj.documents}
        if len(docs) != len(obj.documents) or len({p.id for p in obj.passages}) != len(obj.passages):
            raise ValueError("Duplicate identifiers")
        for p in obj.passages:
            if p.document_id not in docs or p.start < 0 or p.end <= p.start or docs[p.document_id].text[p.start:p.end] != p.text:
                raise ValueError("Invalid source offset")
        obj.bm25 = BM25([p.text for p in obj.passages])
        obj.vectors = np.load(root/"vectors.npy", allow_pickle=False) if meta["hybrid"] else None
        if obj.vectors is not None and (obj.vectors.ndim != 2 or len(obj.vectors) != len(obj.passages) or not np.isfinite(obj.vectors).all()):
            raise ValueError("Invalid vectors")
        if need_hybrid and not meta["hybrid"]:
            raise ValueError("This index does not include embeddings")
        obj.encoder = load_encoder(obj.config) if need_hybrid else None
        obj.index_seconds, obj.bm25_index_seconds = meta["index_seconds"], meta["bm25_index_seconds"]
        return obj
