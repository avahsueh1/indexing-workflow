import json
from pathlib import Path
import unittest
from indexing_workflow.event_frames import frame_alignment, normalized_date, dates_overlap, role_matches
from indexing_workflow.event_checker import sentence_citation, SentenceVerifier, EventConnectionExplorer
from indexing_workflow.connection_demo import event_card
from indexing_workflow.claim_verifier import decision

def role(name, head=None, modifiers=()):
    return {"text":name,"head":head or name.lower(),"head_is_proper":True,"names":[name.lower()],
            "persons":[],"modifiers":list(modifiers),"unresolved":False}
def frame(actor="Harbor Council", action="remove", target="restriction", **extra):
    return dict(actor=role(actor),target=role(target) if target else None, action=action,family=action,
                negated=False,uncertain=False,dates=[],versions=[],values=[],conditions=set(),scope=set(),**extra)

class EventGuardTests(unittest.TestCase):
    def test_participant_and_target_must_match_even_with_shared_name(self):
        claim=frame()
        source=frame(actor="Harbor Council employees")
        self.assertFalse(frame_alignment(source,claim)["aligned"])
        source=frame()
        source["target"]=role("restriction patents",head="patent")
        self.assertFalse(frame_alignment(source,claim)["aligned"])

    def test_explicit_opposition_not_unrelated_numbers(self):
        a,b=frame(),frame()
        a["negated"]=True
        self.assertTrue(frame_alignment(a,b)["explicit_opposition"])
        a["negated"]=False
        a["values"],b["values"]=["12","30"],["7"]
        self.assertFalse(frame_alignment(a,b)["explicit_opposition"])

    def test_dates_versions_conditions_and_plans(self):
        a,b=frame(),frame()
        a["dates"],b["dates"]=[normalized_date("January 3, 2025")],["2025-01-03"]
        self.assertTrue(frame_alignment(a,b)["aligned"])
        b["dates"]=["2025-01-04"]
        self.assertFalse(frame_alignment(a,b)["aligned"])
        a["dates"]=b["dates"]=[]
        a["versions"],b["versions"]=["1.2"],["1.3"]
        self.assertFalse(frame_alignment(a,b)["aligned"])
        a["versions"]=b["versions"]=[]
        a["conditions"]={"approved"}
        self.assertFalse(frame_alignment(a,b)["aligned"])
        a["conditions"]=set()
        a["uncertain"]=True
        self.assertFalse(frame_alignment(a,b)["aligned"])
        self.assertTrue(dates_overlap(["---01-03"],["2025-01-03"]))

    def test_generic_role_modifiers_and_unresolved_pronoun(self):
        a,b=role("uptake",modifiers=["glucose"]),role("uptake",modifiers=["oxygen"])
        self.assertFalse(role_matches(a,b))
        b=a.copy()
        b["unresolved"]=True
        self.assertFalse(role_matches(a,b))

    def test_sentence_quote_unicode_offsets(self):
        context={"start":10,"end":35,"text":"🚀 Intro. Harbor reopened.","sha256":"old"}
        scores={"evidence":{"start":9,"end":25,"text":"Harbor reopened."}}
        got=sentence_citation(context,scores)
        self.assertEqual((got["start"],got["end"]),(19,35))
        self.assertEqual(got["context_start"],10)

    def test_html_escapes_extracted_role(self):
        f=frame(actor="<script>bad</script>")
        self.assertNotIn("<script>",event_card(f))
        self.assertIn("&lt;script&gt;",event_card(f))

class RealParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from indexing_workflow.event_frames import EventParser
            cls.parser=EventParser()
        except (ImportError,OSError) as exc:
            raise unittest.SkipTest("Optional pinned spaCy model not installed") from exc

    def aligned(self,source,claim):
        return [frame_alignment(s,c) for s in self.parser.parse(source) for c in self.parser.parse(claim)]

    def test_passive_purchase_and_executive_alias(self):
        self.assertTrue(any(a["aligned"] for a in self.aligned(
            "Cedar Freight was purchased by Birch Logistics on 2025-03-12.",
            "Birch Logistics acquired Cedar Freight.")))
        self.assertTrue(any(a["aligned"] for a in self.aligned(
            "Elara Systems announced that chief executive Noor Patel stepped down on 2025-10-02.",
            "Noor Patel resigned as chief executive of Elara Systems.")))

    def test_staff_threat_and_unrelated_patent_sale_abstain(self):
        class Overconfident:
            def score(self,pairs):
                return [{"assessment":"model_scored","entailment":.99,"contradiction":.005,"neutral":.005} for _ in pairs]
        verifier=SentenceVerifier(Overconfident(),self.parser)
        score=verifier.score([("Elara Systems staff threatened to resign next month unless their working hours changed.",
                              "Noor Patel resigned as chief executive of Elara Systems.")])[0]
        self.assertEqual(decision(score,.9),"insufficient_evidence")
        self.assertFalse(any(a["aligned"] for a in self.aligned(
            "Kestrel Studio bought Pixel Workshop on 2025-09-03.",
            "Kestrel Studio sold all Pixel Workshop patents to a foreign government.")))

    def test_negative_nli_requires_opposing_event(self):
        class Overconfident:
            def score(self,pairs):
                return [{"assessment":"model_scored","entailment":.005,"contradiction":.99,"neutral":.005} for _ in pairs]
        verifier=SentenceVerifier(Overconfident(),self.parser)
        pairs=[("Harbor Council lifted the water restriction.","Harbor Council lifted the water restriction."),
               ("Harbor Council did not lift the water restriction.","Harbor Council lifted the water restriction.")]
        self.assertEqual([decision(s,.9) for s in verifier.score(pairs)],["insufficient_evidence","refuted"])

    def test_no_claim_keeps_connections_unverified(self):
        from indexing_workflow.connection_index import ConnectionIndex
        from indexing_workflow.data import Document
        config=json.loads(Path("benchmarks/connection_run.json").read_text())
        docs=[Document("a","x","A","Harbor Tunnel reopened on 2025-01-03."),
              Document("b","x","B","Harbor Tunnel reopened on 2025-02-03.")]
        result=EventConnectionExplorer(ConnectionIndex(docs,config),parser=self.parser).explore("Harbor Tunnel")
        self.assertEqual(result["claim_status"],"not_assessed")
        self.assertTrue(all(c["assessment"]=="unverified" for c in result["connections"]))
        self.assertEqual(result["connections"][0]["relation"],"possible_development")

if __name__=="__main__":
    unittest.main()
