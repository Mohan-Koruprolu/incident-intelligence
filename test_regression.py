import unittest
from correlate import correlate

class CorrelationTests(unittest.TestCase):
    def test_order_and_service(self):
        events=[{"timestamp":70,"service":"a"},{"timestamp":0,"service":"a"},{"timestamp":10,"service":"b"},{"timestamp":20,"service":"a"}]
        groups=correlate(events,60)
        self.assertEqual(len(groups),2)
        self.assertEqual(len(groups[0]["events"]),3)
    def test_gap(self):
        self.assertEqual(len(correlate([{"timestamp":0,"service":"a"},{"timestamp":61,"service":"a"}])),2)
    def test_empty(self):
        self.assertEqual(correlate([]),[])
