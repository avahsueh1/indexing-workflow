import json
from pathlib import Path
import tempfile
import sqlite3
import unittest
from indexing_workflow.mail_harness.agent import ACTION_SCHEMA,AgentEvidence,ChatBackend,answer_question
from indexing_workflow.mail_harness.media import MediaConfig
from indexing_workflow.mail_harness.store import EvidenceStore

class ScriptedBackend:
    def __init__(self,actions):
        self.actions=iter(actions)
    def complete(self,messages,max_tokens=384):
        return {"text":json.dumps(next(self.actions)),"usage":{"prompt_tokens":100,"completion_tokens":20},
                "seconds":0.01,"estimated_api_cost_usd":None,"finish_reason":"stop","model":"scripted-test-only"}

class AgentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.source=self.root/"messages.mail.json"
        self.source.write_text(json.dumps([
            {"id":"a","subject":"PROJECT_42 choice","body_text":"Use the blue label.","sent_at":"2025-01-01T10:00:00Z"},
            {"id":"b","in_reply_to":"a","subject":"PROJECT_42 correction","body_text":"Use the green label instead.","sent_at":"2025-01-02T10:00:00Z"}]))
        self.store=EvidenceStore(self.root/"store")
        self.store.ingest(self.source,"demo",MediaConfig(enabled=False))
        bridge=AgentEvidence(self.store,"demo")
        self.ref=next(bridge.unit_ref[r["id"]] for r in self.store.db.execute("SELECT id,text FROM units") if "green" in r["text"])
    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
    def final(self):
        return {"action":"answer","status":"supported","answer":"Use the green label.","citations":[self.ref],"memory_note":"PROJECT_42 now uses green."}
    def test_real_agent_loop_counts_every_model_turn_and_returns_sources(self):
        result=answer_question(self.store,"demo","PROJECT_42 label",ScriptedBackend([{"action":"search","query":"green"},self.final()]))
        self.assertEqual(result["usage"]["prompt_tokens"],200)
        self.assertEqual(result["model_calls"],2)
        self.assertEqual(result["answer"]["source_citations"][0]["text"],"Use the green label instead.")
        self.assertEqual(result["tool_calls"],2)
    def test_invented_citation_fails_instead_of_being_rewritten(self):
        action={**self.final(),"citations":["E9999"]}
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([action]),max_model_calls=1)
        self.assertIsNone(result["answer"])
        self.assertIn("not delivered",result["error"])
    def test_memory_reopens_sources_and_stales_after_update(self):
        first=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),save_note=True)
        self.assertEqual(first["saved_note"]["status"],"unverified_note")
        review=self.store.note_for_review(first["saved_note"]["id"],"demo")
        self.store.review_note(review["note_id"],"approved","test reviewer","human","The correction explicitly says to use green.",review["review_token"],"demo")
        second=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),mode="memory")
        initial=json.loads(second["trace"][0]["messages"][1]["content"].split("\nEvidence:\n",1)[1])
        self.assertEqual(len(initial["notes"]),1)
        self.assertIn(self.ref,second["visible_refs"])
        self.assertIn("Use the green label instead.",second["trace"][0]["messages"][1]["content"])
        self.source.write_text(json.dumps([{"id":"changed","body_text":"Use orange now."}]))
        self.store.ingest(self.source,"demo",MediaConfig(enabled=False))
        self.assertEqual(self.store.memory("PROJECT_42","demo"),[])
    def test_retrieval_without_memory_does_not_deliver_notes(self):
        answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),save_note=True)
        packet=AgentEvidence(self.store,"demo",memory_enabled=False).search("PROJECT_42")
        self.assertEqual(packet.get("memory_notes"),[])

    def test_default_memory_excludes_pending_notes_and_experiment_is_explicit(self):
        answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),save_note=True)
        normal=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),mode="memory")
        experimental=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),mode="memory",allow_unreviewed_memory=True)
        self.assertEqual(normal["memory_policy"],"approved_only")
        self.assertFalse(any(t["name"]=="open_evidence" for t in normal["tools"]))
        self.assertEqual(experimental["memory_policy"],"experimental_pending")
        initial=json.loads(experimental["trace"][0]["messages"][1]["content"].split("\nEvidence:\n",1)[1])
        self.assertEqual(len(initial["notes"]),1)
        self.assertIn(self.ref,experimental["visible_refs"])

    def test_partial_memory_does_not_hide_uncached_answer_part(self):
        rows=json.loads(self.source.read_text())
        rows.append({"id":"gate","subject":"PROJECT_42 delivery gate","body_text":"The delivery gate is Gate C."})
        self.source.write_text(json.dumps(rows))
        self.store.ingest(self.source,"demo",MediaConfig(enabled=False))
        bridge=AgentEvidence(self.store,"demo")
        green=bridge.ref_unit[self.ref]
        saved=self.store.remember("PROJECT_42 uses the green label.",[self.store.open(green,"demo")["citation"]],"demo")
        opened=self.store.note_for_review(saved["id"],"demo")
        rationale="AUDIT_ONLY_DETAIL: the cited correction explicitly selects the green label."
        self.store.review_note(saved["id"],"approved","audit reviewer","human",rationale,opened["review_token"],"demo")
        gate=next(r["id"] for r in self.store.db.execute("SELECT id,text FROM units") if "Gate C" in r["text"])
        final={**self.final(),"answer":"Use green; the gate is C.","citations":[self.ref,bridge.unit_ref[gate]]}
        result=answer_question(self.store,"demo","PROJECT_42 label and delivery gate",ScriptedBackend([final]),mode="memory")
        self.assertIsNone(result["error"])
        prompt=result["trace"][0]["messages"][1]["content"]
        self.assertIn("Gate C",prompt)
        self.assertNotIn("AUDIT_ONLY_DETAIL",prompt)
        self.assertNotIn("audit reviewer",prompt)
        self.assertEqual(prompt.count("Use the green label instead."),1)
        self.assertEqual(self.store.note_for_review(saved["id"],"demo")["review"]["rationale"],rationale)
        self.assertEqual(result["memory_context_policy"],"source_search_plus_compact_notes_v1")

    def test_memory_reopens_saved_slice_not_unrelated_prefix(self):
        bridge=AgentEvidence(self.store,"demo")
        uid=bridge.ref_unit[self.ref]
        cite=self.store.open(uid,"demo",start=8,max_chars=5)["citation"]
        saved=self.store.remember("PROJECT_42 color",[cite],"demo")
        opened=self.store.note_for_review(saved["id"],"demo")
        self.store.review_note(saved["id"],"approved","test reviewer","human","The saved excerpt names green.",opened["review_token"],"demo")
        packet=bridge.memory("PROJECT_42")
        self.assertEqual(packet["reopened_sources"][0]["text"],"green")
        self.assertEqual(bridge.seen[self.ref]["citation"],cite)

    def test_two_notes_on_distinct_slices_keep_both_supporting_quotes(self):
        bridge=AgentEvidence(self.store,"demo")
        uid=bridge.ref_unit[self.ref]
        for label,start,length in [("color",8,5),("replacement",20,7)]:
            cite=self.store.open(uid,"demo",start=start,max_chars=length)["citation"]
            saved=self.store.remember("PROJECT_42 "+label,[cite],"demo")
            opened=self.store.note_for_review(saved["id"],"demo")
            self.store.review_note(saved["id"],"approved","test reviewer","human",
                "The cited slice supports this narrow test note.",opened["review_token"],"demo")
        packet=bridge.memory("PROJECT_42")
        self.assertEqual(len(packet["notes"]),2)
        self.assertEqual(len(packet["reopened_sources"]),1)
        text=packet["reopened_sources"][0]["text"]
        self.assertIn("green",text)
        self.assertIn("instead",text)

    def test_mcp_omits_review_audit_but_keeps_decision_and_citations(self):
        from indexing_workflow.mail_harness.tools import ToolSession
        bridge=AgentEvidence(self.store,"demo")
        cite=self.store.open(bridge.ref_unit[self.ref],"demo")["citation"]
        saved=self.store.remember("PROJECT_42 uses green",[cite],"demo")
        opened=self.store.note_for_review(saved["id"],"demo")
        self.store.review_note(saved["id"],"approved","operator identity","human","AUDIT_ONLY rationale names the exact green-label source.",opened["review_token"],"demo")
        packet=ToolSession(self.store,"demo").call("find_memory",{"query":"PROJECT_42"})
        self.assertEqual(packet[0]["review"],{"decision":"approved"})
        self.assertEqual(packet[0]["citations"],[cite])
        self.assertNotIn("AUDIT_ONLY",json.dumps(packet))

    def test_scoring_accepts_only_declared_equivalent_messages(self):
        from benchmarks.agent_eval import evaluate_attempt
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]))
        case={"answerable":True,"patterns":["green"],"groups":[{"mids":["a","b"]}]}
        self.assertTrue(evaluate_attempt(result,case,self.store)["automatic_pass"])
        case["groups"]=[{"mids":["a"]}]
        self.assertFalse(evaluate_attempt(result,case,self.store)["automatic_pass"])

    def test_scoring_requires_the_requested_sample_time(self):
        from benchmarks.agent_eval import evaluate_attempt
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]))
        case={"answerable":True,"patterns":["green"],"groups":[{"min_seconds":2,"max_seconds":2}]}
        for timestamp,expected in [(1.99,False),(2,True),(2.01,False)]:
            result["answer"]["source_citations"][0]["locator"]={"start_seconds":timestamp}
            self.assertEqual(evaluate_attempt(result,case,self.store)["automatic_pass"],expected)
    def test_full_context_is_complete_and_one_model_call(self):
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([self.final()]),mode="full_context")
        self.assertEqual(len(result["visible_refs"]),2)
        self.assertEqual(result["tool_calls"],0)
        self.assertEqual(result["model_calls"],1)
    def test_tool_budget_is_finite_and_missing_answer_is_failure(self):
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([{"action":"search","query":"label"}]),max_model_calls=1)
        self.assertIsNone(result["answer"])
        self.assertIn("budget",result["error"])
    def test_remote_cleartext_and_missing_key_are_rejected(self):
        with self.assertRaises(ValueError):
            ChatBackend("http://example.invalid/v1")
        with self.assertRaises(ValueError):
            ChatBackend(api_key_env="ABSENT_MAIL_AGENT_TEST_KEY_82")
    def test_source_instructions_are_data_and_no_shell_action_exists(self):
        bridge=AgentEvidence(self.store,"demo")
        with self.assertRaises(ValueError):
            bridge.dispatch({"action":"execute_shell","query":"anything"},True)

    def test_long_question_keeps_full_model_question_and_bounds_initial_search(self):
        question=("PROJECT_42 "+("Please consider the attached instructions. "*50))[:1900]
        final={**self.final(),"memory_note":"Relevant source-backed finding. "*30}
        result=answer_question(self.store,"demo",question,ScriptedBackend([final]),save_note=True)
        self.assertIsNone(result["error"])
        self.assertEqual(result["question"],question)
        self.assertLessEqual(len(result["tools"][0]["arguments"]["query"]),512)
        self.assertLessEqual(len(self.store.memory("PROJECT_42","demo",include_unreviewed=True)[0]["note"]),2000)
    def test_empty_model_answer_is_not_success(self):
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([{**self.final(),"answer":" "}]),max_model_calls=1)
        self.assertIsNone(result["answer"])
        self.assertIn("empty",result["error"])
    def test_nontext_memory_note_is_rejected(self):
        result=answer_question(self.store,"demo","PROJECT_42",ScriptedBackend([{**self.final(),"memory_note":42}]),max_model_calls=1)
        self.assertIsNone(result["answer"])
        self.assertIn("Memory note",result["error"])

    def test_alias_catalog_survives_restart_without_reading_all_sources(self):
        first=AgentEvidence(self.store,"demo")
        uid=first.ref_unit[self.ref]
        self.store.close()
        self.store=EvidenceStore(self.root/"store")
        def authorize(action,table,column,db,trigger):
            if action==sqlite3.SQLITE_READ and table in {"units","messages"}:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        self.store.db.set_authorizer(authorize)
        try:
            reopened=AgentEvidence(self.store,"demo")
            self.assertEqual(reopened.ref_unit[self.ref],uid)
        finally:
            self.store.db.set_authorizer(None)
    def test_reference_catalog_refreshes_after_source_change(self):
        before=AgentEvidence(self.store,"demo")
        old=before.ref_unit[self.ref]
        self.source.write_text(json.dumps([{"id":"changed","subject":"PROJECT_42","body_text":"Only orange now."}]))
        self.store.ingest(self.source,"demo",MediaConfig(enabled=False))
        after=AgentEvidence(self.store,"demo")
        self.assertNotIn(old,after.unit_ref)
        result=after.search("orange")
        self.assertEqual(len(result["evidence"]),1)

    def test_each_action_schema_requires_its_payload(self):
        variants={v["properties"]["action"]["const"]:v for v in ACTION_SCHEMA["oneOf"]}
        self.assertTrue({"answer","status","citations","memory_note"}.issubset(variants["answer"]["required"]))
        self.assertIn("query",variants["search"]["required"])
        self.assertIn("ref",variants["open"]["required"])

    def test_long_memory_question_is_bounded_without_losing_user_question(self):
        question="PROJECT_42 "+"label "*200
        result=answer_question(self.store,"demo",question,ScriptedBackend([self.final()]),mode="memory")
        self.assertIsNone(result["error"])
        self.assertEqual(result["question"],question)


    def test_concurrent_metadata_change_rejects_stale_answer_and_note(self):
        outer=self
        class ChangingBackend(ScriptedBackend):
            def complete(self,messages,max_tokens=384):
                response=super().complete(messages,max_tokens)
                rows=json.loads(outer.source.read_text())
                rows[1]["participants"]={"from":"PERSON_99"}
                outer.source.write_text(json.dumps(rows))
                outer.store.ingest(outer.source,"demo",MediaConfig(enabled=False))
                return response
        result=answer_question(self.store,"demo","PROJECT_42",ChangingBackend([self.final()]),save_note=True)
        self.assertIsNone(result["answer"])
        self.assertIn("changed",result["error"])
        self.assertEqual(result["model_calls"],1)
        self.assertEqual(result["usage"]["prompt_tokens"],100)
        self.assertGreater(result["current_revision"],result["revision"])
        self.assertEqual(self.store.stats("demo")["active_notes"],0)

if __name__=="__main__":
    unittest.main()

