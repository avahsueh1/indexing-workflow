import json
from pathlib import Path
import tempfile
import unittest
from indexing_workflow.data import Document, make_passages
from indexing_workflow.diversity import diversify
from indexing_workflow.connection_index import ConnectionIndex
from indexing_workflow.connections import ConnectionExplorer, evidence, date_key
from indexing_workflow.claim_verifier import decision, summarize_decisions
from indexing_workflow.connection_demo import render

class StubVerifier:
    def score(self, pairs):
        return [{"assessment":"model_scored","entailment":.01 if "remained closed" in p else .98,
                 "contradiction":.98 if "remained closed" in p else .01,"neutral":.01} for p,h in pairs]

class ConnectionTests(unittest.TestCase):
    def config(self):
        return json.loads(Path("benchmarks/connection_run.json").read_text())

    def test_document_caps_preserve_order_and_do_not_fill_with_duplicates(self):
        docs=[Document("a","x","A","one two\n\nthree four"),Document("b","x","B","five six"),Document("c","x","C","seven eight")]
        passages=make_passages(docs,2)
        ranking=[(0,9),(0,9),(1,8),(2,7),(3,6)]
        self.assertEqual(diversify(ranking,passages,3,1),[(0,9),(2,7),(3,6)])
        self.assertEqual(diversify(ranking[:3],passages,3,1),[(0,9)])
        with self.assertRaises(ValueError):
            diversify(ranking,passages,0,1)

    def test_exact_unicode_offsets_after_metadata_prefix(self):
        doc=Document("a","x","A","Title: Hidden Publisher\nSource: Other\n🚀 Aurora launched successfully.")
        p=make_passages([doc])[0]
        cite=evidence(p,doc)
        self.assertEqual(cite["text"],"🚀 Aurora launched successfully.")
        self.assertEqual(doc.text[cite["start"]:cite["end"]],cite["text"])
        blank=Document("b","x","B","Title: Only Metadata")
        self.assertEqual(evidence(make_passages([blank])[0],blank)["text"],"")

    def test_nli_neutral_or_skipped_is_not_refutation(self):
        self.assertEqual(decision({"assessment":"not_assessed"},.9),"insufficient_evidence")
        self.assertEqual(decision({"assessment":"model_scored","entailment":.1,"contradiction":.2,"neutral":.7},.9),"insufficient_evidence")
        self.assertEqual(summarize_decisions(["supported","refuted"]),"conflicting")

    def test_explicit_claim_connections_and_full_citations(self):
        docs=[Document("a","x","A","Harbor Tunnel reopened to cars.","","fixture","2025-01-01"),
              Document("b","x","B","Harbor Tunnel remained closed to cars.","","fixture","2025-01-01")]
        result=ConnectionExplorer(ConnectionIndex(docs,self.config()),StubVerifier()).explore("Harbor Tunnel","Harbor Tunnel reopened to cars.")
        self.assertEqual(result["claim_status"],"conflicting")
        self.assertEqual(result["connections"][0]["relation"],"conflicting_accounts")
        self.assertEqual(result["question_answerability"],"not_assessed")
        self.assertFalse(result["connections"][0]["same_event_established"])
        for side in ("left","right"):
            c=result["connections"][0][side]
            self.assertEqual(next(d.text for d in docs if d.id==c["document_id"])[c["start"]:c["end"]],c["text"])

    def test_no_model_never_reports_supported_claim(self):
        docs=[Document("a","x","A","Harbor Tunnel reopened to cars."),Document("b","x","B","Harbor Tunnel reopened to traffic.")]
        result=ConnectionExplorer(ConnectionIndex(docs,self.config())).explore("Harbor Tunnel","Harbor Tunnel reopened.")
        self.assertEqual(result["claim_status"],"not_assessed")
        self.assertTrue(all(c["assessment"]=="unverified" for c in result["connections"]))

    def test_subject_guard_rejects_unrelated_high_scoring_stub(self):
        docs=[Document("a","x","A","Harbor Tunnel reopened to cars."),Document("b","x","B","Lumen Telescope reopened its camera shutter.")]
        result=ConnectionExplorer(ConnectionIndex(docs,self.config()),StubVerifier()).explore("Harbor Tunnel","Harbor Tunnel reopened to cars.")
        wrong=next(x for x in result["retrieved"] if x["citation"]["document_id"]=="b")
        self.assertEqual(wrong["claim_assessment"]["decision"],"insufficient_evidence")

    def test_saved_index_fingerprints_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as root:
            docs=[Document("a","x","A","A valid source passage.")]
            index=ConnectionIndex(docs,self.config())
            index.save(root)
            saved=ConnectionIndex.load(root)
            self.assertEqual(saved.passages,index.passages)
            path=Path(root)/"documents.json"
            path.write_text(path.read_text()+" ")
            with self.assertRaises(ValueError):
                ConnectionIndex.load(root)

    def test_html_escapes_document_and_query_content(self):
        docs=[Document("a","x","<script>x</script>","Harbor Tunnel <img src=x onerror=alert(1)>","javascript:alert(1)")]
        result=ConnectionExplorer(ConnectionIndex(docs,self.config())).explore("<script>alert(1)</script> Harbor Tunnel")
        html=render(result,interactive=True)
        self.assertNotIn("<script>",html)
        self.assertNotIn('href="javascript:',html)
        self.assertIn("&lt;script&gt;",html)
        self.assertIn('name="claim"',html)

    def test_passage_conflict_with_unknown_or_different_dates_stays_unverified(self):
        class ContradictionVerifier:
            def score(self, pairs):
                return [{"assessment":"model_scored","entailment":.005,"contradiction":.99,"neutral":.005} for _ in pairs]
        for first, second, expected in [("", "", "possible_change_or_conflict"),
                                        ("2025-01-01", "2025-01-02", "possible_change_or_conflict"),
                                        ("2025-01-01", "2025-01-01", "conflicting_accounts")]:
            docs=[Document("a","x","A","Harbor Tunnel reopened.","","fixture",first),
                  Document("b","x","B","Harbor Tunnel remained closed.","","fixture",second)]
            result=ConnectionExplorer(ConnectionIndex(docs,self.config()),ContradictionVerifier()).explore("Harbor Tunnel")
            self.assertEqual(result["connections"][0]["relation"],expected)
            self.assertEqual(result["claim_status"],"not_assessed")
            if expected=="possible_change_or_conflict":
                self.assertEqual(result["connections"][0]["assessment"],"unverified")

    def test_publication_dates_are_calendar_dates_not_event_order(self):
        self.assertEqual(date_key("2024-01-03T12:00:00Z"),"2024-01-03")
        self.assertIsNone(date_key("sometime later"))

if __name__=="__main__":
    unittest.main()
