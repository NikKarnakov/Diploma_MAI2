"""HTTP-слой интерфейса 0.5, без LLM и внешних зависимостей."""
import json
from pathlib import Path
import threading
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from app import Handler
from agents import analyze

ROOT=Path(__file__).resolve().parents[1]
class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.data=json.loads((ROOT/"data/portfolio.json").read_text(encoding="utf-8"))
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
    def request(self,path,body=None):
        req=Request(self.base+path, data=json.dumps(body).encode() if body is not None else None,
                    headers={"Content-Type":"application/json"})
        with urlopen(req,timeout=10) as response:
            return response.status,response.headers.get("Content-Type"),response.read()
    def test_assets_and_samples(self):
        for path,ctype in [("/","text/html"),("/style.css","text/css"),("/app.js","application/javascript"),("/mai-logo.png","image/png")]:
            code,typ,body=self.request(path)
            self.assertEqual(code,200)
            self.assertTrue(typ.startswith(ctype))
            self.assertGreater(len(body),100)
        for path in ["/api/sample","/api/sample-blocked","/api/sample-on-time","/api/sample-v021","/api/sample-original"]:
            self.assertIn("projects",json.loads(self.request(path)[2]))
    def test_preview_has_only_input_loads(self):
        status,_,body=self.request("/api/preview",{"portfolio":self.data})
        p=json.loads(body)
        self.assertEqual(status,200)
        self.assertEqual(set(p),{"loads"})
        self.assertEqual(p["loads"][0]["hours"],26)
        self.assertEqual(p["loads"][0]["excess_hours"],6)
    def test_invalid_preview(self):
        with self.assertRaises(HTTPError) as err:
            self.request("/api/preview",{"portfolio":{"projects":[]}})
        self.assertEqual(err.exception.code,400)
    def test_analysis_unchanged(self):
        _,_,body=self.request("/api/analyze",{"portfolio":self.data,"mode":"coordinated"})
        actual=json.loads(body)
        expected=analyze(self.data,"coordinated")
        self.assertEqual(actual["verification_summary"],expected["verification_summary"])
        self.assertEqual(actual["negotiation_cases"],expected["negotiation_cases"])
        self.assertEqual(actual["messages"],expected["messages"])
        self.assertEqual(actual["version"],"0.3")  # расчётный режим прежней версии
        self.assertEqual(actual["verification_summary"]["excess_after"],0)
