import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from searchbench_cli import main, validate_cases, enrich
from searchbench import evaluate
from searchbench_report import html_report
from searchbench_adapters import make_search

class ExtendedTests(unittest.TestCase):
    def test_bad_dataset(self):
        for bad in ([],{},[{"query":"a","relevant":[1]}]):
            with self.assertRaises(ValueError):
                validate_cases(bad)

    def test_categories_and_offline_latency(self):
        report=enrich(evaluate([{"query":"a","relevant":["a"],"category":"typo"}],lambda q:[q]),False)
        self.assertEqual(report["categories"]["typo"]["ndcg"],1)
        self.assertNotIn("latency_ms",report["mean"])
        self.assertNotIn("latency_ms",report["cases"][0])

    def test_live_latency(self):
        report=enrich(evaluate([{"query":"a","relevant":["a"]}],lambda q:[q]),True)
        self.assertGreaterEqual(report["mean"]["p95_latency_ms"],0)

    def test_html_escaping(self):
        report=evaluate([{"query":"<script>","relevant":["a"]}],lambda q:["a"])
        html=html_report({"<script>":report})
        self.assertNotIn("<script>",html)
        self.assertIn("&lt;script&gt;",html)

    def test_cli_and_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            cases=root/"cases.json"
            ranks=root/"rank.json"
            out=root/"report.json"
            html=root/"report.html"
            cases.write_text(json.dumps([{"query":"a","relevant":["a"]}]))
            ranks.write_text(json.dumps({"a":["b"]}))
            args=[str(cases),str(ranks),"--output",str(out),"--html",str(html)]
            self.assertEqual(main(args),0)
            self.assertEqual(main(args+["--min-ndcg","0.5"]),1)
            self.assertEqual(json.loads(out.read_text())[str(ranks)]["mean"]["ndcg"],0)
            self.assertTrue(html.exists())

    def test_adapter_responses(self):
        fixtures={
            "typesense":{"hits":[{"document":{"id":"a"}}]},
            "elasticsearch":{"hits":{"hits":[{"_id":"a"}]}},
            "meilisearch":{"hits":[{"id":"a"}]},
            "json":{"ids":["a"]},
        }
        for kind,data in fixtures.items():
            with self.subTest(kind=kind), patch("searchbench_adapters.build_opener") as build:
                response=MagicMock()
                response.__enter__.return_value.read.return_value=json.dumps(data).encode()
                build.return_value.open.return_value=response
                config={"type":kind,"url":"http://localhost:9000","index":"items","query_by":"title"}
                self.assertEqual(make_search(config)("a"),["a"])
                request=build.return_value.open.call_args.args[0]
                self.assertEqual(request.get_method(),"GET" if kind=="typesense" else "POST")

    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            make_search({"type":"json","url":"file:///tmp/test"})

    def test_missing_secret(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ValueError):
                make_search({"type":"json","url":"https://example.test","api_key_env":"SECRET"})
