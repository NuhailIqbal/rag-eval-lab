import unittest

from evaluate import evaluate


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.cases = [
            {"id": "a", "evidence": ["facts"], "answer_terms": ["14 days"]},
            {"id": "b", "evidence": [], "answer_terms": []},
        ]
        self.predictions = [
            {"id": "a", "answer": "14 days.", "abstained": False,
             "retrieved_ids": ["facts"], "citations": ["facts"], "latency_ms": 2},
            {"id": "b", "answer": "", "abstained": True,
             "retrieved_ids": [], "citations": [], "latency_ms": 5},
        ]
        self.documents = {"facts", "irrelevant"}

    def test_evidence_and_abstention_pass(self):
        report = evaluate(self.cases, self.predictions, self.documents)
        self.assertEqual(report["answerable_pass_rate"], 1)
        self.assertEqual(report["abstention_pass_rate"], 1)
        self.assertEqual(report["latency_p95_ms"], 5)

    def test_wrong_citation_and_invented_answer_fail(self):
        self.predictions[0]["citations"] = ["irrelevant"]
        self.predictions[1]["answer"] = "An invented answer."
        report = evaluate(self.cases, self.predictions, self.documents)
        self.assertEqual(report["answerable_pass_rate"], 0)
        self.assertEqual(report["abstention_pass_rate"], 0)

    def test_prediction_ids_must_match(self):
        with self.assertRaisesRegex(ValueError, "Prediction IDs differ"):
            evaluate(self.cases, self.predictions[:1], self.documents)

    def test_duplicate_predictions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate ID"):
            evaluate(self.cases, self.predictions + self.predictions[:1], self.documents)
