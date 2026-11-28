"""BM25, corpus-trained LSI, optional pretrained embeddings, and rank fusion."""
from __future__ import annotations

from collections import Counter
import math
import os
import re
import unicodedata

# Small matrices do not benefit from many BLAS workers.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

STOP = set("a an and are as at be been being but by can could did do does for from had has have how i if in into is it its may more most not of on or our should so than that the their them then there these they this those to was were what when where which who why will with would you your".split())


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"\w+(?:[-.]\w+)*", unicodedata.normalize("NFKC", text).casefold())
            if t not in STOP and (len(t) > 1 or t.isdigit())]


def ranked(scores, limit: int | None = None) -> list[tuple[int, float]]:
    hits = [(i, float(s)) for i, s in enumerate(scores) if math.isfinite(float(s)) and s > 1e-10]
    hits.sort(key=lambda item: (-item[1], item[0]))
    return hits if limit is None else hits[:limit]


class BM25:
    def __init__(self, texts):
        self.counts = [Counter(tokens(t)) for t in texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.avg_length = sum(self.lengths) / max(1, len(texts)) or 1
        df = Counter(t for c in self.counts for t in c)
        self.idf = {t: math.log(1 + (len(texts) - n + .5) / (n + .5)) for t, n in df.items()}
        postings = {}
        for i, counts in enumerate(self.counts):
            for term, f in counts.items():
                value = self.idf[term] * f * 2.5 / (f + 1.5 * (.25 + .75 * self.lengths[i] / self.avg_length))
                postings.setdefault(term, []).append((i, value))
        self.postings = {term: (np.array([i for i, _ in rows], dtype=np.int64),
                                np.array([v for _, v in rows])) for term, rows in postings.items()}

    def scores(self, query):
        scores = np.zeros(len(self.counts))
        for term in sorted(set(tokens(query))):
            if term in self.postings:
                indices, values = self.postings[term]
                scores[indices] += values
        return scores


class LSI:
    """TF-IDF + truncated SVD, fitted only to documents, never evaluation questions.

    This is latent semantic indexing, NOT a pretrained neural embedding model.
    Dense SVD is intentionally limited to small experiments.
    """
    def __init__(self, texts, dimensions=16):
        counts = [Counter(tokens(t)) for t in texts]
        df = Counter(t for c in counts for t in c)
        self.vocab = {t: i for i, t in enumerate(sorted(df))}
        if len(texts) * len(self.vocab) > 20_000_000:
            raise ValueError("LSI demo matrix is too large; use a sparse/ANN backend for this corpus")
        self.idf = np.array([math.log((1 + len(texts)) / (1 + df[t])) + 1 for t in self.vocab])
        matrix = self._matrix(counts)
        _, singular, vt = np.linalg.svd(matrix, full_matrices=False)
        k = min(dimensions, len(singular))
        self.components = vt[:k].T
        self.vectors = self._normalize(matrix @ self.components)

    @staticmethod
    def _normalize(matrix):
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.maximum(norms, 1e-12)

    def _matrix(self, counts):
        out = np.zeros((len(counts), len(self.vocab)))
        for i, count in enumerate(counts):
            for term, frequency in count.items():
                if term in self.vocab:
                    out[i, self.vocab[term]] = (1 + math.log(frequency)) * self.idf[self.vocab[term]]
        return self._normalize(out)

    def scores(self, query):
        q = self._normalize(self._matrix([Counter(tokens(query))]) @ self.components)
        return self.vectors @ q[0]


class SparseLSI(LSI):
    """Sparse-row TF-IDF and seeded randomized SVD, requiring only NumPy.

    Stores nonzero term weights and O((passages + vocabulary) * rank) arrays,
    never the full passages-by-vocabulary matrix. No pretrained model or labels.
    """
    def __init__(self, texts, dimensions=64, seed=42, power_iterations=2, oversamples=16):
        if not texts or dimensions < 1:
            raise ValueError("Sparse LSI needs documents and positive dimensions")
        counts = [Counter(tokens(t)) for t in texts]
        df = Counter(t for c in counts for t in c)
        self.vocab = {t: i for i, t in enumerate(sorted(df))}
        self.idf = np.array([math.log((1 + len(texts)) / (1 + df[t])) + 1 for t in self.vocab])
        if not self.vocab:
            self.components = np.zeros((0, 1))
            self.vectors = np.zeros((len(texts), 1))
            return
        rows = []
        for count in counts:
            indices = np.array([self.vocab[t] for t in count], dtype=np.int64)
            values = np.array([(1 + math.log(f)) * self.idf[self.vocab[t]] for t, f in count.items()])
            values /= max(float(np.linalg.norm(values)), 1e-12)
            rows.append((indices, values))
        width = min(dimensions + oversamples, len(texts), len(self.vocab))
        def multiply(right):
            return np.array([values @ right[indices] for indices, values in rows])
        def transpose_multiply(right):
            result = np.zeros((len(self.vocab), right.shape[1]))
            for i, (indices, values) in enumerate(rows):
                result[indices] += values[:, None] * right[i]
            return result
        rng = np.random.default_rng(seed)
        q, _ = np.linalg.qr(multiply(rng.standard_normal((len(self.vocab), width))), mode="reduced")
        for _ in range(power_iterations):
            z, _ = np.linalg.qr(transpose_multiply(q), mode="reduced")
            q, _ = np.linalg.qr(multiply(z), mode="reduced")
        _, _, vt = np.linalg.svd(transpose_multiply(q).T, full_matrices=False)
        self.components = vt[:min(dimensions, width)].T
        self.vectors = self._normalize(multiply(self.components))

    def scores(self, query):
        count = Counter(t for t in tokens(query) if t in self.vocab)
        if not count:
            return np.zeros(len(self.vectors))
        indices = [self.vocab[t] for t in count]
        weights = np.array([(1 + math.log(f)) * self.idf[self.vocab[t]] for t, f in count.items()])
        vector = weights @ self.components[indices]
        vector /= max(float(np.linalg.norm(vector)), 1e-12)
        return self.vectors @ vector


class Neural:
    def __init__(self, texts, model="sentence-transformers/all-MiniLM-L6-v2", revision=None):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Install the optional neural extra: pip install '.[neural]'") from exc
        self.model = SentenceTransformer(model, revision=revision)
        self.vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def scores(self, query):
        return self.vectors @ self.model.encode(query, normalize_embeddings=True)


def rrf(*lists, k=60):
    scores = Counter()
    for hits in lists:
        for position, (index, _) in enumerate(hits, 1):
            scores[index] += 1 / (k + position)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))
