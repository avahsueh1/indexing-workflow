"""Pretrained retrieval experiment; all graph and index inputs are documents only."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np

from .chunking import packed_passages
from .data import Document, Passage, corpus_hash, make_passages
from .graph import EvidenceGraph
from .grounded_graph import GroundedGraph
from .retrieval import BM25, ranked, rrf, tokens


def load_models(config):
    import torch
    from sentence_transformers import SentenceTransformer, CrossEncoder
    torch.set_num_threads(2)
    encoder = SentenceTransformer(config['encoder'], revision=config['encoder_revision'], device='cpu', trust_remote_code=False)
    reranker = CrossEncoder(config['reranker'], revision=config['reranker_revision'], device='cpu', trust_remote_code=False, max_length=512)
    return encoder, reranker


def gate(query, hits, passages, lexical):
    q = set(tokens(query))
    evidence = {t for i, _ in hits[:3] for t in tokens(passages[i].text)}
    coverage = len(q & evidence) / max(1, len(q))
    return not lexical or not hits or coverage < .25, coverage


def rerank_candidates(candidates, scores):
    """Cannot introduce a passage outside the fixed candidate budget."""
    return sorted(((i, float(scores[i])) for i, _ in candidates), key=lambda x: (-x[1], x[0]))


class NeuralWorkflow:
    def __init__(self, documents, config, mode, encoder, reranker):
        if mode not in config['chunk_modes']:
            raise ValueError('Unknown chunk mode')
        if not documents:
            raise ValueError('No documents')
        self.documents, self.config, self.mode = documents, config, mode
        self.encoder, self.reranker = encoder, reranker
        started = time.perf_counter()
        count = lambda text: len(encoder.tokenizer.encode(text, add_special_tokens=True, truncation=False))
        self.passages = (packed_passages(documents, config['max_words'], count, config['packed_max_tokens'])
                         if mode == 'packed' else make_passages(documents, config['max_words']))
        text = [p.text for p in self.passages]
        lengths = [count(t) for t in text]
        chunk_s = time.perf_counter() - started
        stage = time.perf_counter()
        self.bm25 = BM25(text)
        bm25_s = time.perf_counter() - stage
        stage = time.perf_counter()
        self.vectors = np.asarray(encoder.encode(text, batch_size=64, normalize_embeddings=True, show_progress_bar=True), dtype=np.float32)
        embedding_s = time.perf_counter() - stage
        stage = time.perf_counter()
        self.legacy = EvidenceGraph(self.passages)
        legacy_s = time.perf_counter() - stage
        stage = time.perf_counter()
        self.graph = GroundedGraph(self.passages, documents)
        graph_s = time.perf_counter() - stage
        self.metadata = {'schema': 1, 'config': config, 'mode': mode, 'corpus_sha256': corpus_hash(documents),
                         'document_count': len(documents), 'passage_count': len(text),
                         'token_lengths': {'max': max(lengths), 'median': float(np.median(lengths)),
                                           'encoder_truncated_passages': sum(n > encoder.max_seq_length for n in lengths)},
                         'encoder_max_tokens': encoder.max_seq_length,
                         'stage_seconds': dict(chunking=chunk_s, bm25=bm25_s, embeddings=embedding_s, legacy_graph=legacy_s, grounded_graph=graph_s),
                         'index_seconds': time.perf_counter() - started,
                         'graph_counts': {'entities': len(self.graph.entities), 'mentions': len(self.graph.mentions),
                                          'events': len(self.graph.events), 'rejected_aliases': len(self.graph.rejected_aliases)}}

    def save(self, path):
        """No evaluation queries, labels, answers or reranker scores enter this cache."""
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        (path / 'documents.json').write_text(json.dumps([asdict(d) for d in self.documents]), encoding='utf-8')
        (path / 'passages.json').write_text(json.dumps([asdict(p) for p in self.passages]), encoding='utf-8')
        np.save(path / 'vectors.npy', self.vectors, allow_pickle=False)
        # Fingerprint exact saved spans, model settings and vector bytes.
        self.metadata['files_sha256'] = {name: sha256((path / name).read_bytes()).hexdigest()
                                         for name in ('documents.json', 'passages.json', 'vectors.npy')}
        (path / 'state.json').write_text(json.dumps(self.metadata, indent=2), encoding='utf-8')

    @classmethod
    def load(cls, path, encoder=None, reranker=None):
        path = Path(path)
        obj = cls.__new__(cls)
        obj.metadata = json.loads((path / 'state.json').read_text(encoding='utf-8'))
        if obj.metadata['schema'] != 1:
            raise ValueError('Unsupported neural index schema')
        for name, expected in obj.metadata['files_sha256'].items():
            if sha256((path / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f'Index fingerprint mismatch: {name}')
        obj.config, obj.mode = obj.metadata['config'], obj.metadata['mode']
        obj.encoder, obj.reranker = (encoder, reranker) if encoder is not None and reranker is not None else load_models(obj.config)
        obj.documents = [Document(**d) for d in json.loads((path / 'documents.json').read_text(encoding='utf-8'))]
        obj.passages = [Passage(**p) for p in json.loads((path / 'passages.json').read_text(encoding='utf-8'))]
        if corpus_hash(obj.documents) != obj.metadata['corpus_sha256']:
            raise ValueError('Corpus fingerprint mismatch')
        obj.vectors = np.load(path / 'vectors.npy', allow_pickle=False)
        if obj.vectors.shape[0] != len(obj.passages):
            raise ValueError('Vector count mismatch')
        docs = {d.id: d for d in obj.documents}
        if any(docs[p.document_id].text[p.start:p.end] != p.text for p in obj.passages):
            raise ValueError('Invalid passage offsets')
        obj.bm25 = BM25([p.text for p in obj.passages])
        obj.legacy = EvidenceGraph(obj.passages)
        obj.graph = GroundedGraph(obj.passages, obj.documents)
        return obj

    def encode_queries(self, queries):
        return self.encoder.encode([self.config['query_prefix'] + q for q in queries], batch_size=64,
                                   normalize_embeddings=True, show_progress_bar=False)

    def search(self, query, methods=None, vector=None, top_k=10):
        methods = methods or self.config['methods']
        if set(methods) - set(self.config['methods']) or top_k < 1:
            raise ValueError('Invalid search method or result count')
        if any(m.endswith('rerank') for m in methods) and top_k > self.config['rerank_depth']:
            raise ValueError('Result count exceeds reranker candidate budget')
        start = time.perf_counter()
        lexical = ranked(self.bm25.scores(query))
        hits, paths, candidate_sets = {'bm25': lexical}, {}, {}
        if any(m != 'bm25' for m in methods):
            vector = self.encode_queries([query])[0] if vector is None else vector
            # Cosine rankings include finite negative scores; no lexical score cutoff.
            scores = self.vectors @ vector
            dense = [(int(i), float(scores[i])) for i in np.argsort(-scores, kind='stable')[:self.config['candidate_depth']]]
            hits['dense'] = dense
            hybrid = rrf(lexical[:self.config['candidate_depth']], dense, k=self.config['rrf_k'])
            hits['hybrid'] = hybrid
            if 'legacy_graph' in methods:
                expanded, paths['legacy_graph'] = self.legacy.expand(hybrid)
                hits['legacy_graph'] = rrf(hybrid[:30], expanded, k=self.config['rrf_k'])
            if 'hybrid_rerank' in methods:
                candidate_sets['hybrid_rerank'] = hybrid[:self.config['rerank_depth']]
            for method in ('filtered_graph_rerank', 'event_graph_rerank'):
                if method in methods:
                    expanded, paths[method] = self.graph.expand(hybrid, query, self.config['candidate_depth'], events=method == 'event_graph_rerank')
                    candidate_sets[method] = rrf(hybrid[:30], expanded, k=self.config['rrf_k'])[:self.config['rerank_depth']]
        pairs = sorted({i for candidates in candidate_sets.values() for i, _ in candidates})
        rerank_start = time.perf_counter()
        if pairs:
            values = self.reranker.predict([[query, self.passages[i].text] for i in pairs], batch_size=32, show_progress_bar=False)
            scores = dict(zip(pairs, np.asarray(values).reshape(-1)))
            if not all(np.isfinite(v) for v in scores.values()):
                raise ValueError('Nonfinite reranker output')
            for method, candidates in candidate_sets.items():
                hits[method] = rerank_candidates(candidates, scores)
        rerank_s = time.perf_counter() - rerank_start
        output = {}
        for method in methods:
            selected = hits[method][:top_k]
            declined, coverage = gate(query, selected, self.passages, lexical)
            output[method] = {'abstained': declined, 'query_token_coverage': coverage,
                              'results': [{'passage_id': self.passages[i].id, 'document_id': self.passages[i].document_id,
                                           'score': float(score), 'graph_path': paths.get(method, {}).get(i)} for i, score in selected]}
        return {'methods': output, 'shared_wall_seconds': time.perf_counter() - start,
                'reranker_unique_pairs': len(pairs), 'shared_rerank_seconds': rerank_s}
