import json
import tempfile
import unittest
from benchmarks.evidence_requirements_eval import build
from indexing_workflow.mail_harness.agent import AgentEvidence,answer_question
from indexing_workflow.mail_harness.coverage import matches,prepare,search,validate_all
from indexing_workflow.mail_harness.tools import ToolSession


class Backend:
    def __init__(self,actions):
        self.actions=iter(actions)
    def complete(self,messages,max_tokens=384):
        return {"text":json.dumps(next(self.actions)),"usage":{"prompt_tokens":100,"completion_tokens":20},
                "seconds":0,"estimated_api_cost_usd":None,"model":"scripted-test-only"}


class RequirementsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store,self.cases=build(self.temp.name,threads=3)
    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
    def test_both_modalities_and_exact_frame_are_retrieved(self):
        for case in self.cases:
            bridge=AgentEvidence(self.store,"synthetic")
            bridge.search(case["question"])
            packet=prepare(bridge,case["requirements"])
            visible={i["id"] for i in bridge.seen.values()}
            self.assertTrue(set(case["gold_units"])<=visible)
            self.assertEqual(bool(packet["missing_structural_evidence"]),not bool(case["gold_units"]))
            self.assertLessEqual(len(bridge.tool_events),3)
    def test_wrong_project_and_time_do_not_match(self):
        r=self.cases[1]["requirements"][0]
        item=search(self.store,r,"synthetic")["evidence"][0]
        self.assertFalse(matches(self.store,"synthetic",item,{**r,"entity":"PROJECT_9001"}))
        self.assertFalse(matches(self.store,"synthetic",item,{**r,"seconds":6}))
        self.assertFalse(matches(self.store,"synthetic",item,{**r,"mime":"image"}))
    def test_missing_scope_and_unsampled_time_stay_missing(self):
        r=self.cases[1]["requirements"][0]
        self.assertEqual(search(self.store,r,"other")["evidence"],[])
        self.assertEqual(search(self.store,{**r,"seconds":2.01},"synthetic")["evidence"],[])
    def test_schema_rejects_invalid_requirements(self):
        good=self.cases[1]["requirements"][0]
        for bad in [{**good,"entity":"[REDACTED]"},{**good,"seconds":True},{**good,"seconds":float("nan")},
                    {**good,"seconds":-1},{**good,"expected_answer":"READY"},{**good,"query":""}]:
            with self.assertRaises(ValueError):
                validate_all([bad])
        with self.assertRaises(ValueError):
            validate_all([good]*5)
    def test_mcp_budget_and_provenance_are_preserved(self):
        session=ToolSession(self.store,"synthetic",max_calls=1,max_output_chars=4000)
        result=session.call("search_required_evidence",{"requirement":self.cases[1]["requirements"][0],"max_chars":2500})
        self.assertLessEqual(len(json.dumps(result)),4000)
        self.assertTrue(result["evidence"])
        self.assertTrue(self.store.valid_citation(result["evidence"][0]["citation"],"synthetic"))
        self.assertEqual(session.call("search_required_evidence",{"requirement":self.cases[1]["requirements"][0]})["error"],"session_budget_exhausted")
    def test_partial_supported_answer_is_retried_then_validated(self):
        case=self.cases[0]
        bridge=AgentEvidence(self.store,"synthetic")
        refs=[bridge.unit_ref[u] for u in case["gold_units"]]
        answer={"action":"answer","status":"supported","answer":"Gate and weekday from supplied sources.","citations":refs,"memory_note":""}
        result=answer_question(self.store,"synthetic",case["question"],Backend([{**answer,"citations":refs[:1]},answer]),
            max_model_calls=2,requirements=case["requirements"])
        self.assertIsNone(result["error"])
        self.assertEqual(result["model_calls"],2)
        self.assertIn("lacks required source coverage",result["trace"][1]["messages"][-2]["content"])
    def test_exhausted_budget_does_not_fabricate_an_answer_or_note(self):
        case=self.cases[0]
        bridge=AgentEvidence(self.store,"synthetic")
        answer={"action":"answer","status":"supported","answer":"Partial answer","citations":[bridge.unit_ref[case["gold_units"][0]]],"memory_note":"Do not save"}
        result=answer_question(self.store,"synthetic",case["question"],Backend([answer]),max_model_calls=1,save_note=True,requirements=case["requirements"])
        self.assertIsNone(result["answer"])
        self.assertNotIn("saved_note",result)
    def test_uncertainty_is_not_labeled_semantically_verified(self):
        case=self.cases[2]
        answer={"action":"answer","status":"unsupported","answer":"No sampled frame at nine seconds was found.","citations":[],"memory_note":""}
        result=answer_question(self.store,"synthetic",case["question"],Backend([answer]),requirements=case["requirements"])
        self.assertEqual(result["semantic_verification"],"not_independently_verified")
        self.assertTrue(result["evidence_requirements"]["missing_visible"])


if __name__=="__main__":
    unittest.main()
