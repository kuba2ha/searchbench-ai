import unittest
from searchbench import metrics, evaluate

class MetricsTests(unittest.TestCase):
    def test_perfect(self):
        self.assertEqual(metrics(["a","b"],["a","b"]),{"ndcg":1.0,"mrr":1.0,"recall":1.0})
    def test_duplicate(self):
        self.assertEqual(metrics(["a","a"],["a","b"])["recall"],0.5)
    def test_rank(self):
        self.assertEqual(metrics(["x","a"],["a"])["mrr"],0.5)
    def test_empty(self):
        self.assertEqual(metrics([],[])["ndcg"],0.0)
    def test_evaluate(self):
        self.assertEqual(evaluate([{"query":"a","relevant":["a"]}],lambda q:[q])["mean"]["recall"],1.0)
    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            metrics([],[],0)
