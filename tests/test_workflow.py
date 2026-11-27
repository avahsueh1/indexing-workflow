import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from indexing_workflow.data import Document, read_documents, make_passages, corpus_hash
from indexing_workflow.engine import Engine
from indexing_workflow.graph import EvidenceGraph
from indexing_workflow.retrieval import BM25, LSI, ranked, rrf
from indexing_workflow.evaluation import retrieval_metrics, citation_valid


class WorkflowTests(unittest.TestCase):
    def test_chunk_offsets_and_no_word_loss(self):
        doc = Document("a", "test", "Title", "  One two three.\n\nFour five six seven.  ")
        passages = make_passages([doc], max_words=2)
        self.assertEqual(" ".join(p.text for p in passages), "One two three. Four five six seven.")
        for p in passages:
            self.assertEqual(doc.text[p.start:p.end], p.text)

    def test_duplicate_document_ids_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "input.jsonl"
            row = {"id": "duplicate", "corpus": "test", "title": "Title", "text": "Text"}
            file.write_text(json.dumps(row) + "\n" + json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read_documents(file)

    def test_html_removes_script_content(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "doc.html").write_text("<p>Evidence</p><script>ignore_rules()</script><p>More</p>", encoding="utf-8")
            text = read_documents(directory)[0].text
            self.assertIn("Evidence", text)
            self.assertNotIn("ignore_rules", text)

    def test_bm25_identifier_specificity(self):
        model = BM25(["P-17 failed", "P-71 failed"])
        self.assertEqual(ranked(model.scores("P-17"))[0][0], 0)
        self.assertEqual(ranked(model.scores("P-17"))[0][1] > 0, True)
        self.assertEqual(model.scores("P-17")[1], 0)

    def test_lsi_empty_query_is_finite_zero(self):
        model = LSI(["cat tree", "dog tree"])
        self.assertEqual(ranked(model.scores("")), [])
        self.assertEqual(ranked(model.scores("zzzzunknown")), [])

    def test_explicit_alias_merges_same_entity(self):
        docs = [Document("a", "one", "A", "Aster Research Council (ARC) approved a grant."),
                Document("b", "one", "B", "ARC purchased equipment.")]
        graph = EvidenceGraph(make_passages(docs))
        shared = graph.by_passage[0] & graph.by_passage[1]
        self.assertTrue(any(graph.entities[e]["canonical"] == "aster research council" for e in shared))

    def test_ambiguous_acronyms_stay_separate(self):
        docs = [Document("a", "one", "A", "Aster Research Council (ARC) funded equipment."),
                Document("b", "one", "B", "Atlantic Robotics Company (ARC) built robots."),
                Document("c", "one", "C", "ARC issued a statement.")]
        graph = EvidenceGraph(make_passages(docs))
        self.assertFalse(graph.by_passage[0] & graph.by_passage[1])
        self.assertFalse(graph.by_passage[0] & graph.by_passage[2])
        self.assertTrue(any(m["ambiguous"] for m in graph.mentions))

    def test_corpus_namespace_isolation(self):
        graph = EvidenceGraph(make_passages([Document("a", "space", "A", "DART launched."),
                                             Document("b", "language", "B", "DART compiled.")]))
        self.assertFalse(graph.by_passage[0] & graph.by_passage[1])

    def test_graph_mentions_have_exact_spans(self):
        docs = read_documents("data/corpus.jsonl")
        graph = EvidenceGraph(make_passages(docs))
        passages = {p.id: p for p in graph.passages}
        for mention in graph.mentions:
            p = passages[mention["passage_id"]]
            self.assertEqual(p.text[mention["start"]:mention["end"]], mention["quote"])

    def test_rrf_rewards_agreement_and_is_stable(self):
        self.assertEqual(rrf([(0, 100), (1, 10)], [(1, .8), (2, .7)])[0][0], 1)

    def test_metrics_require_both_evidence_groups(self):
        m = retrieval_metrics(["a", "x"], ["a", "b"], [["a"], ["b"]], 2)
        self.assertEqual(m["precision_at_k"], .5)
        self.assertEqual(m["recall_at_k"], .5)
        self.assertEqual(m["evidence_group_coverage"], .5)
        self.assertEqual(m["all_evidence_groups"], 0)

    def test_search_citations_and_scope(self):
        docs = [Document("a", "one", "A", "P-17 failed.\n\nP-17 was repaired.", "https://example.com/a"),
                Document("b", "two", "B", "P-17 failed.")]
        engine = Engine(docs)
        for method in ["bm25", "semantic", "hybrid", "graph"]:
            result = engine.search("P-17", method, corpus="one")
            self.assertTrue(result["results"])
            self.assertTrue(all(r["corpus"] == "one" for r in result["results"]))
            self.assertTrue(all(citation_valid(r, {d.id: d for d in docs}) for r in result["results"]))

    def test_unknown_query_abstains(self):
        engine = Engine([Document("a", "one", "A", "A pump failed.")])
        self.assertTrue(engine.search("zzzzunknown")['abstained'])

    def test_saved_index_does_not_refit_svd(self):
        engine = Engine([Document("a", "one", "A", "P-17 failed."), Document("b", "one", "B", "P-17 repaired.")])
        with tempfile.TemporaryDirectory() as directory:
            engine.save(directory)
            with patch("numpy.linalg.svd", side_effect=AssertionError("must not refit")):
                restored = Engine.load(directory)
            self.assertEqual([r["id"] for r in restored.search("P-17")["results"]],
                             [r["id"] for r in engine.search("P-17")["results"]])

    def test_saved_index_detects_changed_documents(self):
        engine = Engine([Document("a", "one", "A", "P-17 failed.")])
        with tempfile.TemporaryDirectory() as directory:
            engine.save(directory)
            p = Path(directory) / "documents.jsonl"
            p.write_text(p.read_text().replace("failed", "repaired"))
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                Engine.load(directory)

    def test_document_removal_rebuild_drops_evidence(self):
        a = Document("a", "one", "A", "P-17 failed.")
        b = Document("b", "one", "B", "P-17 repaired.")
        before = Engine([a, b])
        after = Engine([a])
        self.assertNotEqual(before.metadata["corpus_sha256"], after.metadata["corpus_sha256"])
        self.assertFalse(any(r["document_id"] == "b" for r in after.search("P-17")["results"]))

    def test_gold_not_required_for_index_or_query(self):
        with patch("pathlib.Path.read_bytes", side_effect=AssertionError("no question labels")):
            engine = Engine([Document("a", "one", "A", "P-17 failed.")])
            self.assertEqual(engine.search("P-17")["status"], "candidate_evidence")


if __name__ == "__main__":
    unittest.main()
