import json, subprocess, sys, tempfile, unittest
from pathlib import Path

class AlertCLI(unittest.TestCase):
    def test_webhook_to_groups(self):
        alerts=[{"labels":{"service":"api","alertname":"Slow"},"startsAt":"2026-01-01T00:00:00Z"},{"labels":{"service":"api","alertname":"Error"},"startsAt":"2026-01-01T00:00:30Z"}]
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"alerts.json"
            p.write_text(json.dumps({"alerts":alerts}))
            groups=json.loads(subprocess.check_output([sys.executable,"prometheus.py",str(p)],text=True,timeout=10))
        self.assertEqual(len(groups),1)
        self.assertEqual(len(groups[0]["events"]),2)
    def test_benchmark(self):
        report=json.loads(subprocess.check_output([sys.executable,"benchmark.py","--count","1000","--repeats","2"],text=True,timeout=10))
        self.assertEqual(report["events"],1000)
        self.assertEqual(len(report["samples_seconds"]),2)
