from collections import Counter
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from indexing_workflow.benchmarks import coverage_metrics, load_corpus, load_questions, aggregate
from indexing_workflow.data import Document
from indexing_workflow.engine import Engine
from indexing_workflow.retrieval import BM25, LSI, SparseLSI, tokens


class BenchmarkTests(unittest.TestCase):
    def test_repeated_passages_cannot_inflate_document_metrics(self):
        m = coverage_metrics(["a", "a", "a", "x", "b"], ["a", "b"], 5)
        self.assertEqual(m["document_recall"], 1)
        self.assertEqual(m["all_gold_documents"], 1)
        self.assertEqual(m["unique_gold_precision"], .4)
        self.assertLess(m["novel_document_ndcg"], 1)
        self.assertEqual(coverage_metrics(["a"] * 10, ["a", "b"], 10)["document_recall"], .5)
        self.assertIsNone(coverage_metrics(["a"], [], 5)["document_recall"])

    def test_bm25_postings_preserve_original_formula(self):
        texts = ["alpha alpha beta", "beta gamma", "gamma delta delta delta"]
        model = BM25(texts)
        expected = []
        for count, length in zip(model.counts, model.lengths):
            score = sum(model.idf[t] * count[t] * 2.5 /
                        (count[t] + 1.5 * (.25 + .75 * length / model.avg_length))
                        for t in ("alpha", "gamma") if count[t])
            expected.append(score)
        np.testing.assert_allclose(model.scores("gamma alpha alpha"), expected, atol=1e-12)

    def test_sparse_lsi_matches_exact_svd_when_full_rank(self):
        texts = ["cat kitten tree", "dog puppy tree", "bird wings sky", "puppy dog kitten"]
        exact, sparse = LSI(texts, dimensions=4), SparseLSI(texts, dimensions=4)
        for query in ("cat tree", "dog", "wings sky", "unseen", ""):
            np.testing.assert_allclose(exact.scores(query), sparse.scores(query), atol=1e-10)

    def test_sparse_lsi_deterministic_and_empty_vocabulary(self):
        texts = ["alpha beta", "beta gamma", "alpha delta", "epsilon delta"]
        a, b = SparseLSI(texts, dimensions=2), SparseLSI(texts, dimensions=2)
        np.testing.assert_allclose(a.scores("alpha"), b.scores("alpha"), atol=1e-12)
        self.assertEqual(SparseLSI(["and the"]).scores("cat").tolist(), [0])

    def test_sparse_index_round_trip_and_no_quadratic_links(self):
        docs = [Document("a", "test", "A", "NASA launches rockets."),
                Document("b", "test", "B", "NASA studies space.")]
        engine = Engine(docs, semantic="sparse_lsi")
        with tempfile.TemporaryDirectory() as directory:
            engine.save(directory, include_graph_links=False)
            graph = json.loads((Path(directory) / "graph.json").read_text())
            self.assertFalse(graph["links_materialized"])
            self.assertEqual(graph["links"], [])
            with patch("numpy.linalg.svd", side_effect=AssertionError("do not refit")):
                restored = Engine.load(directory)
            np.testing.assert_allclose(engine.semantic.scores("rockets"), restored.semantic.scores("rockets"))
            self.assertTrue(restored.graph.by_entity)

    def test_indexing_never_reads_question_file(self):
        row = {"title": "Story", "author": "A", "source": "Source", "published_at": "2024-01-01",
               "category": "science", "url": "https://example.com/story", "body": "NASA launched a rocket."}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "multihop"
            root.mkdir()
            (root / "corpus.json").write_text(json.dumps([row]))
            (root / "MultiHopRAG.json").write_text("NOT VALID JSON - MUST NOT BE READ")
            engine = Engine(load_corpus("multihop", directory), semantic="sparse_lsi")
            self.assertEqual(len(engine.documents), 1)

    def test_scifact_selects_test_qrels_without_inventing_nulls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "scifact"
            (root / "qrels").mkdir(parents=True)
            (root / "queries.jsonl").write_text('\n'.join(json.dumps({"_id": str(i), "text": "Claim"}) for i in [1, 2, 3]))
            (root / "qrels/test.tsv").write_text("query-id\tcorpus-id\tscore\n2\t10\t1\n")
            q = load_questions("scifact", directory, [Document("sci-10", "scifact", "Title", "Abstract")])
            self.assertEqual([r["id"] for r in q], ["sci-q2"])
            self.assertTrue(q[0]["answerable"])
            with self.assertRaisesRegex(ValueError, "Unknown gold"):
                load_questions("scifact", directory, [])


if __name__ == "__main__":
    unittest.main()
