import json
from pathlib import Path
import tempfile
import unittest
from indexing_workflow.mail_harness.lindo import configure
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore
from indexing_workflow.mail_harness.transcripts import parse

class LindoTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.source=self.root/"messages.mail.json"
        self.store=EvidenceStore(self.root/"index")
        configure(self.store,"delivery","engagement-a.generation-1")
    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
    def ingest(self,rows,scope="delivery",media=None):
        self.source.write_text(json.dumps(rows),encoding="utf-8")
        return self.store.ingest(self.source,scope,media or MediaConfig(enabled=False))
    def rows(self):
        return [
            {"id":"a","participants":{"from":"Mira Talven <mira.talven@zentrova.example>"},"body_text":"Sent the report."},
            {"id":"b","participants":{"from":"MIRA TALVEN <mira.talven@other.example>"},"body_text":"Approved the review."},
            {"id":"c","body_text":"Mira Talven confirmed delivery."},
            {"id":"quote","body_text":"> Mira Talven confirmed delivery.\nThanks."},
            {"id":"punctuation","body_text":"Mira. Talven is a surname mentioned in a separate sentence."},
            {"id":"generic","participants":{"from":"[REDACTED] <info@zentrova.example>"},"body_text":"[REDACTED] agreed."}]
    def test_delivered_full_name_connects_addresses_and_body_but_not_quote(self):
        self.ingest(self.rows())
        name=self.store.participant("Mira Talven","delivery")
        email=self.store.participant("mira.talven@other.example","delivery")
        self.assertEqual(name["messages"],email["messages"])
        self.assertEqual(len(name["messages"]),3)
        packet=self.store.search("What did Mira Talven do?","delivery",context=False,max_chars=16000)
        matches=[e for e in packet["evidence"] if e["retrieval_reason"]=="delivered_identity_match"]
        self.assertEqual(len({e["message_id"] for e in matches}),3)
        self.assertNotIn("punctuation",{self.store._message(e["message_id"],"delivery")["mid"] for e in matches})
        with self.assertRaises(ValueError):
            self.store.participant("Talven","delivery")
        with self.assertRaises(ValueError):
            self.store.participant("[REDACTED]","delivery")
    def test_namespace_isolation_and_namespace_change_rejected(self):
        self.ingest(self.rows())
        configure(self.store,"other","unrelated-b")
        self.ingest([{"id":"different","participants":{"from":"Mira Talven <mira.talven@zentrova.example>"},"body_text":"Different corpus."}],"other")
        self.assertEqual(len(self.store.participant("Mira Talven","other")["messages"]),1)
        self.assertEqual(len(self.store.participant("Mira Talven","delivery")["messages"]),3)
        with self.assertRaises(ValueError):
            configure(self.store,"delivery","unrelated-b")
    def test_conflicting_address_alias_is_not_merged(self):
        self.ingest([
            {"id":"a","participants":{"from":"Mira Talven <shared@org.example>"},"body_text":"A."},
            {"id":"b","participants":{"from":"Neri Valden <shared@org.example>"},"body_text":"B."}])
        with self.assertRaises(ValueError):
            self.store.participant("shared@org.example","delivery")
        self.assertEqual(len(self.store.participant("Mira Talven","delivery")["messages"]),1)
        self.assertEqual(len(self.store.participant("Neri Valden","delivery")["messages"]),1)
    def test_role_mailbox_does_not_become_a_person(self):
        self.ingest([{"id":"r","participants":{"from":"Mira Talven <support@org.example>"},"body_text":"Receipt."}])
        self.assertTrue(self.store.participant("support@org.example","delivery")["identity"].startswith("MAILBOX:"))
        with self.assertRaises(ValueError):
            self.store.participant("Mira Talven","delivery")
    def test_profile_date_change_stales_notes_and_exposes_context(self):
        self.ingest(self.rows())
        uid=self.store.db.execute("SELECT id FROM units WHERE kind='body' LIMIT 1").fetchone()[0]
        item=self.store.open(uid,"delivery")
        self.store.remember("A saved finding.",[item["citation"]],"delivery")
        configure(self.store,"delivery","engagement-a.generation-1","shifted_by_record_set")
        self.assertEqual(self.store.stats("delivery")["active_notes"],0)
        self.assertEqual(self.store.open(uid,"delivery")["delivery_context"]["date_basis"],"shifted_by_record_set")
    def test_raw_video_rejected_in_lindo_scope(self):
        (self.root/"clip.mp4").write_bytes(b"synthetic test bytes")
        with self.assertRaisesRegex(ValueError,"transcripts"):
            self.ingest([{"id":"v","body_text":"Video","attachments":[{"path":"clip.mp4","mime":"video/mp4"}]}])
    def test_delivered_vtt_preserves_cues_and_citations(self):
        (self.root/"delivery.vtt").write_text("WEBVTT\n\n00:00:05.000 --> 00:00:07.500\nDelivery is Friday.\n",encoding="utf-8")
        result=self.ingest([{"id":"t","body_text":"Delivered transcript.","attachments":[{"path":"delivery.vtt","mime":"text/vtt"}]}],media=MediaConfig(ocr=False,transcribe=False))
        self.assertEqual(result["status"],"complete")
        row=self.store.db.execute("SELECT id FROM units WHERE kind='transcript'").fetchone()
        item=self.store.open(row[0],"delivery")
        self.assertEqual(item["locator"]["start_seconds"],5)
        self.assertEqual(item["locator"]["end_seconds"],7.5)
        self.assertEqual(item["locator"]["extraction"],"delivered_transcript")
        self.assertTrue(self.store.valid_citation(item["citation"],"delivery"))
    def test_srt_and_invalid_cues(self):
        self.assertEqual(parse("1\n00:01:02,000 --> 00:01:04,000\nReady.\n")[0]["start_seconds"],62)
        for bad in ["00:00:03.000 --> 00:00:02.000\nBad", "00:99:00.000 --> 01:00:00.000\nBad", "Undated transcript"]:
            with self.assertRaises(ValueError):
                parse(bad)
    def test_plain_collection_does_not_infer_synthetic_names(self):
        self.ingest(self.rows(),"ordinary")
        with self.assertRaises(ValueError):
            self.store.participant("Mira Talven","ordinary")


    def test_topic_match_is_not_hidden_by_the_bounded_contact_fallback(self):
        rows=[{"id":"mail-"+str(i),"participants":{"from":"Mira Talven <mira.talven@org.example>"},
               "body_text":"Routine ordinary update."} for i in range(100)]
        self.ingest(rows)
        last=self.store.db.execute("SELECT mid FROM messages WHERE scope='delivery' ORDER BY id DESC LIMIT 1").fetchone()[0]
        for row in rows:
            if row["id"]==last:
                row["body_text"]="The quartz shipment was approved."
        self.ingest(rows)
        packet=self.store.search("Mira Talven quartz","delivery",limit=1,context=False,max_chars=8000)
        self.assertEqual(self.store._message(packet["evidence"][0]["message_id"],"delivery")["mid"],last)

if __name__=="__main__":
    unittest.main()
