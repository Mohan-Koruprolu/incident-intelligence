import tempfile
import unittest
from pathlib import Path
import engine
import advisor
from unittest.mock import patch

class SentinelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name)/"memory.db"
        self.addCleanup(self.tmp.cleanup)
    def test_scenarios(self):
        for cause in engine.RULES:
            with self.subTest(cause=cause):
                result = engine.investigate(engine.fixture(cause),self.db)
                self.assertEqual(result["top_cause"],cause)
                self.assertEqual(len(result["candidates"][0]["evidence"]),2)
                self.assertTrue(result["approval_required"])
    def test_healthy(self):
        self.assertIsNone(engine.investigate(engine.fixture(),self.db)["top_cause"])
    def test_single_signal(self):
        event = engine.fixture("cpu_saturation")
        event["logs"] = []
        self.assertIsNone(engine.investigate(event,self.db)["top_cause"])
    def test_competing_hypotheses(self):
        event = engine.fixture("cpu_saturation")
        event["metrics"]["memory_pct"] = 95
        event["logs"].append({"id":"l2","message":"oom"})
        self.assertIsNone(engine.investigate(event,self.db)["top_cause"])
    def test_memory(self):
        engine.confirm(self.db,"checkout","cpu_saturation")
        result = engine.investigate(engine.fixture("cpu_saturation"),self.db)
        self.assertEqual(result["candidates"][0]["prior_confirmations"],1)
    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            engine.investigate({"service":"api","logs":[{}],"metrics":{}},self.db)
    def test_history_does_not_override_missing_evidence(self):
        engine.confirm(self.db,"checkout","memory_leak")
        self.assertIsNone(engine.investigate(engine.fixture(),self.db)["top_cause"])
    def test_runbook_retrieval(self):
        report = engine.investigate(engine.fixture("database_bottleneck"),self.db)
        result = advisor.advise(report)
        self.assertEqual(result["guidance"][0]["source"],"runbook:database")
    def test_advisor_cannot_add_unrelated_tool(self):
        report = engine.investigate(engine.fixture("database_bottleneck"),self.db)
        with patch("advisor.propose",return_value=["storage","database"]):
            result = advisor.advise(report,"dummy")
        self.assertEqual([x["source"] for x in result["guidance"]],["runbook:database"])
if __name__ == "__main__":
    unittest.main()
