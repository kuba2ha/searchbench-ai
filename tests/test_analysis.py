import csv
from pathlib import Path
import tempfile
import unittest
from searchbench_analysis import extended_metrics, compare, write_csv
from searchbench_cli import validate_cases

class AnalysisTests(unittest.TestCase):
    def test_graded_order(self):
        grades={"a":3,"b":1,"c":0}
        self.assertEqual(extended_metrics(["a","b"],grades,2)["ndcg"],1)
        self.assertLess(extended_metrics(["b","a"],grades,2)["ndcg"],1)
    def test_duplicate_and_precision(self):
        m=extended_metrics(["a","a","b"],["a","b"],4)
        self.assertEqual(m["precision"],.5)
        self.assertEqual(m["recall"],1)
        self.assertAlmostEqual(m["map"],(1+2/3)/2)
    def test_empty(self):
        self.assertEqual(sum(extended_metrics([],{},5).values()),0)
    def test_invalid_grade(self):
        for grade in (-1,4,True,0.5):
            with self.assertRaises(ValueError):
                extended_metrics([],{"a":grade})
    def test_comparison(self):
        a={"k":5,"cases":[{"query":"a","category":"test","ndcg":.8}]}
        b={"k":5,"cases":[{"query":"a","category":"test","ndcg":.2}]}
        result=compare(a,b,100)
        self.assertAlmostEqual(result["mean_delta_ndcg"],-.6)
        self.assertEqual(result["regressed"],1)
        self.assertEqual(result["worst_queries"][0]["query"],"a")
    def test_mismatch(self):
        with self.assertRaises(ValueError):
            compare({"k":1,"cases":[]},{"k":2,"cases":[]})
    def test_csv_formula(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.csv"
            write_csv({"=engine":{"cases":[{"query":"=1+1","category":"x","ndcg":1}]}},p)
            with p.open(encoding="utf-8-sig",newline="") as f:
                row=next(csv.DictReader(f))
            self.assertEqual(row["query"],"'=1+1")
            self.assertEqual(row["engine"],"'=engine")
    def test_graded_validation(self):
        self.assertEqual(validate_cases([{"query":"a","relevant":{"x":3}}])[0]["relevant"],{"x":3})
        with self.assertRaises(ValueError):
            validate_cases([{"query":"a","relevant":{"x":4}}])
