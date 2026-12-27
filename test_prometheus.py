import unittest
from prometheus import normalize

class AlertTests(unittest.TestCase):
    def test_timestamp(self):
        r=normalize({"alerts":[{"labels":{"service":"api","alertname":"Slow"},"startsAt":"1970-01-01T00:01:00Z"}]})
        self.assertEqual(r[0]["timestamp"],60)
        self.assertEqual(r[0]["service"],"api")
    def test_naive_timestamp(self):
        with self.assertRaises(ValueError):
            normalize({"alerts":[{"labels":{},"startsAt":"2026-01-01T00:00:00"}]})
