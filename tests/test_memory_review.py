import json
from pathlib import Path
import tempfile
import unittest
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore
from indexing_workflow.mail_harness.tools import ToolSession


class MemoryReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "test.mail.json"
        self.source.write_text(json.dumps([{"id": "a", "subject": "PROJECT_42 label", "body_text": "The label is green."}]))
        self.store = EvidenceStore(self.root / "store")
        self.store.ingest(self.source, "demo", MediaConfig(enabled=False))
        self.cite = self.store.search("PROJECT_42", "demo")["evidence"][0]["citation"]
        self.note = self.store.remember("PROJECT_42 uses a green label.", [self.cite], "demo")

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def decide(self, decision="approved", ticket=None):
        ticket = ticket or self.store.note_for_review(self.note["id"], "demo")
        return self.store.review_note(self.note["id"], decision, "test reviewer", "human",
                                     "The cited source explicitly names the green label.", ticket["review_token"], "demo")

    def test_pending_is_hidden_from_default_search_and_mcp(self):
        self.assertEqual(self.store.memory("PROJECT_42", "demo"), [])
        self.assertEqual(self.store.search("PROJECT_42", "demo")["memory_notes"], [])
        self.assertEqual(ToolSession(self.store, "demo").call("find_memory", {"query": "PROJECT_42"}), [])
        self.assertEqual(self.store.memory("PROJECT_42", "demo", include_unreviewed=True)[0]["review"]["decision"], "pending")

    def test_review_reopens_exact_sources_and_persists_approval(self):
        ticket = self.store.note_for_review(self.note["id"], "demo")
        self.assertEqual(ticket["sources"][0]["text"], "The label is green.")
        self.assertEqual(ticket["sources"][0]["citation"], self.cite)
        self.decide(ticket=ticket)
        self.assertEqual(len(self.store.search("PROJECT_42", "demo")["memory_notes"]), 1)
        self.store.close()
        self.store = EvidenceStore(self.root / "store")
        note = self.store.memory("PROJECT_42", "demo")[0]
        self.assertEqual(note["status"], "reviewed_note")
        self.assertEqual(note["review"]["reviewer_kind"], "human")

    def test_no_approval_without_reopening_or_via_agent_tool(self):
        with self.assertRaises(ValueError):
            self.store.review_note(self.note["id"], "approved", "reviewer", "human", "I inspected all cited sources.", "invented", "demo")
        with self.assertRaises(ValueError):
            ToolSession(self.store, "demo").call("review_note", {})

    def test_rejection_removes_cached_note_even_in_experimental_lookup(self):
        self.decide()
        self.assertTrue(self.store.search("PROJECT_42", "demo")["memory_notes"])
        self.decide("rejected")
        self.assertEqual(self.store.search("PROJECT_42", "demo")["memory_notes"], [])
        self.assertEqual(self.store.memory("PROJECT_42", "demo", include_unreviewed=True), [])
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM note_review_audit").fetchone()[0], 2)

    def test_source_change_blocks_ticket_and_stales_approved_note(self):
        self.decide()
        ticket = self.store.note_for_review(self.note["id"], "demo")
        self.source.write_text(json.dumps([{"id": "a", "subject": "PROJECT_42 label", "body_text": "The label is orange."}]))
        self.store.ingest(self.source, "demo", MediaConfig(enabled=False))
        with self.assertRaises(ValueError):
            self.decide(ticket=ticket)
        self.assertEqual(self.store.memory("PROJECT_42", "demo"), [])

    def test_resaving_note_resets_review_and_tickets(self):
        self.decide()
        ticket = self.store.note_for_review(self.note["id"], "demo")
        self.store.remember("PROJECT_42 uses a green label.", [self.cite], "demo")
        self.assertEqual(self.store.memory("PROJECT_42", "demo"), [])
        with self.assertRaises(ValueError):
            self.decide(ticket=ticket)

    def test_scope_and_one_use_ticket(self):
        with self.assertRaises(ValueError):
            self.store.note_for_review(self.note["id"], "other")
        ticket = self.store.note_for_review(self.note["id"], "demo")
        self.decide(ticket=ticket)
        with self.assertRaises(ValueError):
            self.decide(ticket=ticket)

    def test_legacy_cached_unreviewed_notes_are_not_reused(self):
        self.store.db.execute("DELETE FROM meta WHERE key='memory_review_v1'")
        self.store.db.commit()
        self.store.close()
        self.store = EvidenceStore(self.root / "store")
        self.assertEqual(self.store.memory("PROJECT_42", "demo"), [])
        self.assertEqual(self.store.search("PROJECT_42", "demo")["memory_notes"], [])

    def test_benchmark_receipt_is_bound_to_exact_note_and_sources(self):
        from benchmarks.reviewed_memory_eval import apply_reviews
        from indexing_workflow.mail_harness.mail import digest
        note={"question":"PROJECT_42 label?","note":"The label is green.","citations":[self.cite]}
        decision={"question":note["question"],"note_sha256":digest(note["question"]+"\n"+note["note"]),
                  "citations":note["citations"],"decision":"approved","rationale":"The sole source explicitly states the label color."}
        value={"reviewer":"test reviewer","reviewer_kind":"assistant","decisions":[decision]}
        receipt=self.root/"reviews.json"
        receipt.write_text(json.dumps(value))
        changed={**note,"note":"The label is orange."}
        with self.assertRaises(ValueError):
            apply_reviews(self.store,[changed],receipt)
        audit=apply_reviews(self.store,[note],receipt)
        self.assertEqual(audit[0]["result"]["review"]["decision"],"approved")
        self.assertEqual(audit[0]["result"]["review"]["reviewer_kind"],"assistant")
        self.assertEqual(self.store.memory("PROJECT_42","demo")[0]["note"],note["question"]+"\n"+note["note"])


if __name__ == "__main__":
    unittest.main()
