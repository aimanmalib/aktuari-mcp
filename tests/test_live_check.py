"""live_check against a local stand-in for CoinMarketCap (http.server): no network, no real key."""

import json
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tests.bantu import AKAR, call, env, server, stdio_session

KEY = "uji-" + "nilai-palsu"  # a stand-in; built so it does not look like a real key


class FakeCmc(BaseHTTPRequestHandler):
    seen = []
    status = 200

    def do_GET(self):
        FakeCmc.seen.append({"path": self.path, "key": self.headers.get("X-CMC_PRO_API_KEY")})
        if FakeCmc.status == 200:
            body = {"status": {"timestamp": "2026-12-09T03:00:00.000Z", "error_code": 0, "error_message": None,
                               "credit_count": 1},
                    "data": {"1": {"id": 1, "name": "Bitcoin", "symbol": "BTC", "slug": "bitcoin", "category": "coin",
                                   "date_added": "2010-07-13T00:00:00.000Z", "platform": None}}}
        else:
            body = {"status": {"timestamp": "2026-12-09T03:00:00.000Z", "error_code": 1001,
                               "error_message": "This API Key is invalid.", "credit_count": 0}}
        raw = json.dumps(body).encode()
        self.send_response(FakeCmc.status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


class LiveCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeCmc)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self):
        FakeCmc.seen = []
        FakeCmc.status = 200

    def srv(self, **extra):
        return server(AKTUARI_MCP_CMC_BASE=self.base, **extra)

    def test_header_sent_key_never_in_output(self):
        res = call(self.srv(CMC_API_KEY=KEY), "live_check", {"id": 1})
        self.assertFalse(res["isError"])
        self.assertEqual(FakeCmc.seen, [{"path": "/v2/cryptocurrency/info?id=1", "key": KEY}])
        self.assertNotIn(KEY, json.dumps(res))
        s = res["structuredContent"]
        r = s["receipt"]
        self.assertEqual((r["http_status"], r["credit_count"], r["method"]), (200, 1, "GET"))
        self.assertIn("$CMC_API_KEY", r["curl"])
        self.assertEqual(r["url"], self.base + "/v2/cryptocurrency/info?id=1")
        self.assertTrue(all(v["same"] for v in s["compare"].values()))
        self.assertEqual(s["aktuari"]["symbol"], "BTC")

    def test_no_key_no_call(self):
        res = call(self.srv(), "live_check", {"id": 1})
        self.assertTrue(res["isError"])
        self.assertEqual(res["structuredContent"]["error"], "no_cmc_key")
        self.assertEqual(FakeCmc.seen, [])

    def test_call_limit(self):
        srv = self.srv(CMC_API_KEY=KEY)
        limit = srv.cfg["cmc"]["max_live_calls"]
        for i in range(limit):
            self.assertFalse(call(srv, "live_check", {"id": 1}, mid=i)["isError"])
        res = call(srv, "live_check", {"id": 1}, mid=99)
        self.assertTrue(res["isError"])
        self.assertEqual(res["structuredContent"]["error"], "live_limit")
        self.assertEqual(len(FakeCmc.seen), limit)

    def test_http_error_is_tool_error_with_receipt(self):
        FakeCmc.status = 401
        res = call(self.srv(CMC_API_KEY=KEY), "live_check", {"id": 1})
        self.assertTrue(res["isError"])
        s = res["structuredContent"]
        self.assertEqual((s["error"], s["receipt"]["http_status"]), ("cmc_http", 401))
        self.assertEqual(s["cmc_error"], "This API Key is invalid.")

    def test_bad_id(self):
        res = call(self.srv(CMC_API_KEY=KEY), "live_check", {"id": "1"})
        self.assertEqual(res["structuredContent"]["error"], "bad_id")
        self.assertEqual(FakeCmc.seen, [])

    def test_stdio_key_not_in_stdout_or_stderr(self):
        out, err, rc = stdio_session([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "live_check", "arguments": {"id": 1}}},
        ], AKTUARI_MCP_CMC_BASE=self.base, CMC_API_KEY=KEY)
        self.assertEqual(rc, 0)
        self.assertFalse(out[1]["result"]["isError"])
        self.assertNotIn(KEY, json.dumps(out) + err)
        self.assertEqual(FakeCmc.seen[-1]["key"], KEY)


    def test_readme_snippet_runs_and_its_reply_matches_the_receipt(self):
        receipt = json.loads((AKAR / "docs" / "receipts" / "live-check-2026-12-09.json").read_text(encoding="utf-8"))["receipt"]
        for readme in ("README.md", "README.ms.md"):
            blocks = re.findall(r"```(\w*)\n(.*?)```", (AKAR / readme).read_text(encoding="utf-8"), re.S)
            code = [b for lang, b in blocks if lang == "python" and "live_check" in b]
            shown = [json.loads(b) for lang, b in blocks if lang == "json" and "credit_count" in b]
            self.assertEqual((len(code), len(shown)), (1, 1), readme)
            self.assertIn('os.environ["CMC_API_KEY"]', code[0])
            self.assertEqual(shown[0], {k: receipt[k] for k in shown[0]}, readme)  # every number shown = the recorded receipt
            self.assertIn("$CMC_API_KEY", shown[0]["curl"])
            FakeCmc.seen = []
            p = subprocess.run([sys.executable, "-c", code[0]], cwd=AKAR, capture_output=True, text=True, timeout=60,
                               env=env(AKTUARI_MCP_CMC_BASE=self.base, CMC_API_KEY=KEY))
            self.assertEqual(p.returncode, 0, p.stderr)
            out = json.loads(p.stdout)
            self.assertEqual((out["http_status"], out["credit_count"]), (200, 1), readme)
            self.assertNotIn(KEY, p.stdout + p.stderr)
            self.assertEqual(FakeCmc.seen, [{"path": "/v2/cryptocurrency/info?id=1", "key": KEY}])


if __name__ == "__main__":
    unittest.main()
