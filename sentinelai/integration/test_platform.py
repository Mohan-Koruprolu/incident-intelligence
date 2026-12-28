import os
import unittest
import uuid
from unittest.mock import patch
from fastapi.testclient import TestClient
import warehouse
import workflow
from api import app

class PlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        warehouse.initialize()
        cls.client=TestClient(app)
        cls.headers={"Authorization":"Bearer "+os.environ["APP_API_KEY"]}
    def test_auth(self):
        self.assertEqual(self.client.post("/v1/investigate",json={}).status_code,401)
    def test_readiness_and_metrics(self):
        self.assertEqual(self.client.get("/ready").status_code,200)
        self.assertIn("ai_http_requests_total",self.client.get("/metrics").text)
    def test_database_hypothesis(self):
        event={"service":"payments","metrics":{"db_latency_ms":750},"logs":[{"id":"a","message":"worker: connection pool exhausted"}]}
        res=self.client.post("/v1/investigate",headers=self.headers,json=event)
        self.assertEqual(res.status_code,200,res.text)
        report=res.json()
        self.assertEqual(report["top_cause"],"database_bottleneck")
        self.assertTrue(report["approval_required"])
        self.assertTrue(any(x["source"].startswith("runbook:database") for x in report["guidance"]))
        self.assertFalse(report["errors"])
    def test_conflicting_signals(self):
        event={"service":"api","metrics":{"cpu_pct":99,"disk_pct":99},"logs":[{"id":"a","message":"cpu throttled"},{"id":"b","message":"no space left"}]}
        self.assertIsNone(workflow.investigate(event)["top_cause"])
    def test_missing_logs(self):
        self.assertIsNone(workflow.investigate({"service":"api","metrics":{"memory_pct":99},"logs":[]})["top_cause"])
    def test_confirmation_idempotent(self):
        service=str(uuid.uuid4())
        data={"incident_id":str(uuid.uuid4()),"service":service,"cause":"cpu_saturation","independently_verified":False}
        self.assertEqual(self.client.post("/v1/confirm",headers=self.headers,json=data).status_code,422)
        data["independently_verified"]=True
        self.assertTrue(self.client.post("/v1/confirm",headers=self.headers,json=data).json()["recorded"])
        self.assertFalse(self.client.post("/v1/confirm",headers=self.headers,json=data).json()["recorded"])
        self.assertEqual(warehouse.history(service),{"cpu_saturation":1})
    def test_bounded_retry(self):
        with patch("vector_store.search",side_effect=RuntimeError("temporary")):
            result=workflow.investigate({"service":"api","metrics":{"cpu_pct":99},"logs":[{"id":"a","message":"cpu throttled"}]})
        self.assertEqual(result["trace"].count("retry_retrieval"),2)
        self.assertEqual(result["top_cause"],"cpu_saturation")

    def test_model_output_is_bounded(self):
        import model_provider
        with patch("model_provider.structured",return_value={"tools":["valid","invalid",{}, "valid"]}):
            self.assertEqual(model_provider.select("test",["valid"]),["valid"])
        with patch("model_provider.structured",side_effect=RuntimeError("offline")):
            self.assertEqual(model_provider.select("test",["valid"]),[])
    def test_dashboard_startup(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"platform_dashboard.py"),default_timeout=20).run()
        self.assertFalse(at.exception)
        self.assertTrue(at.button)
