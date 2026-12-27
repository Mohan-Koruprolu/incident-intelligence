import unittest
from evaluate import evaluate

class EvaluationTests(unittest.TestCase):
    def test_one_false_positive(self):
        events=[{"id":"a","incident_id":"x","service":"api","timestamp":0},
                {"id":"b","incident_id":"x","service":"api","timestamp":10},
                {"id":"c","incident_id":"y","service":"api","timestamp":20}]
        result=evaluate(events)
        self.assertEqual(result["tp"],1)
        self.assertEqual(result["fp"],2)
        self.assertAlmostEqual(result["precision"],1/3)
        self.assertEqual(result["recall"],1)
    def test_duplicate_id(self):
        with self.assertRaises(ValueError):
            evaluate([{"id":"a"},{"id":"a"}])
