import csv
import json
from pathlib import Path
import tempfile
import unittest
from benchmarks.event_review import import_reviews,FIELDS
from benchmarks.event_metrics import case_metrics,aggregate

class EventEvaluationTests(unittest.TestCase):
    def test_pending_reviews_are_not_scored_and_invalid_rows_fail(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            mapping=root/"mapping.json"
            mapping.write_text(json.dumps([{"review_id":"Q-1","kind":"question","question_id":"q1"}]))
            sheet=root/"judgments.csv"
            def write(rows):
                with sheet.open("w",newline="") as handle:
                    writer=csv.DictWriter(handle,fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows(rows)
            write([{"review_id":"Q-1"}])
            result=import_reviews(sheet,mapping)
            self.assertEqual((result["completed"],result["pending"]),(0,1))
            write([{"review_id":"Q-1","decision":"supported"}])
            with self.assertRaises(ValueError):
                import_reviews(sheet,mapping)
            write([{"review_id":"Q-1","decision":"supported","reviewer":"Reviewer A","reason":"Both source texts directly support the claim.","confidence":"high"}])
            self.assertEqual(import_reviews(sheet,mapping)["completed"],1)
            write([{"review_id":"Q-1"},{"review_id":"Q-1"}])
            with self.assertRaises(ValueError):
                import_reviews(sheet,mapping)

    def test_missing_connections_and_wrong_assertions_count_separately(self):
        q={"id":"q","gold_decision":"supported","evidence":[
            {"document_id":"a","start":10,"end":30,"stance":"supported"},
            {"document_id":"b","start":0,"end":20,"stance":"supported"}]}
        response={"claim_status":"insufficient_evidence","connections":[],"wall_seconds":1,
                  "retrieved":[{"citation":{"document_id":"a","start":0,"end":25}}]}
        metrics=aggregate([case_metrics(q,response)])
        self.assertEqual(metrics["reference_doc_recall@10"],.5)
        self.assertEqual(metrics["reference_span_recall@10"],0)
        self.assertEqual(metrics["reference_pair_recall"],0)
        self.assertEqual(metrics["answerable_cases_declined"],1)
        self.assertEqual(metrics["incorrect_assertions"],0)
        self.assertIsNone(metrics["decision_precision"])
        response["claim_status"]="refuted"
        metrics=aggregate([case_metrics(q,response)])
        self.assertEqual(metrics["incorrect_assertions"],1)
        self.assertEqual(metrics["supported_or_refuted_recall"],0)
        self.assertEqual(metrics["answerable_cases_declined"],0)
if __name__=="__main__":
    unittest.main()
