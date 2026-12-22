"""Exercise the CLI and HTTP transport without external services."""
from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError

from searchbench_adapters import make_search
from searchbench_cli import main

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_POST(self):
        if self.path == "/redirect":
            self.send_response(307)
            self.send_header("Location", "/search")
            self.end_headers()
            return
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        data=json.dumps({"ids":["a"] if body["query"]=="rain" and body["k"]==3 else []}).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

@contextmanager
def local_server():
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:"+str(server.server_port)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

class IntegrationTests(unittest.TestCase):
    def test_http_and_redirect(self):
        with local_server() as base:
            config={"type":"json","url":base+"/search","size":3}
            self.assertEqual(make_search(config)("rain"),["a"])
            config["url"]=base+"/redirect"
            with self.assertRaises(HTTPError):
                make_search(config)("rain")

    def test_regression_gate_and_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def write(name,data):
                p=root/name
                p.write_text(json.dumps(data),encoding="utf-8")
                return str(p)
            cases=write("cases.json",[{"query":"rain","relevant":{"a":3,"b":1}}])
            baseline=write("base.json",{"rain":["a","b"]})
            candidate=write("candidate.json",{"rain":["b","a"]})
            report=root/"report.json"
            html=root/"report.html"
            csv=root/"report.csv"
            with redirect_stdout(io.StringIO()):
                code=main([cases,baseline,candidate,"--k","2","--compare","--max-regression","0.01","--output",str(report),"--html",str(html),"--csv",str(csv)])
            self.assertEqual(code,1)
            data=json.loads(report.read_text(encoding="utf-8"))
            self.assertLess(data[candidate]["comparison"]["mean_delta_ndcg"],0)
            self.assertIn("Regression analysis",html.read_text(encoding="utf-8"))
            self.assertTrue(csv.exists())

