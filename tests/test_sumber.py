import http.server
import tempfile
import threading
import unittest

from aktuari_mcp import config
from aktuari_mcp.sumber import Sumber, SumberError


class _Site(http.server.BaseHTTPRequestHandler):
    hits = []
    agents = []

    def do_GET(self):
        _Site.hits.append(self.path)
        _Site.agents.append(self.headers.get("User-Agent"))
        if self.path.startswith("/big"):
            body = b"x" * 5000
        elif self.path.startswith("/data"):
            body = b'{"rows": [[1, "BTC"]]}'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class SumberHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Site)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def make(self, cache, **http):
        cfg = config.load({"AKTUARI_MCP_BASE": f"http://127.0.0.1:{self.httpd.server_port}", "AKTUARI_MCP_CACHE": cache})
        cfg["http"].update(http)
        return Sumber(cfg)

    def test_cache_serves_the_second_process_without_a_request(self):
        _Site.hits.clear()
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.make(d).json("/data.json?v=1")["rows"][0][1], "BTC")
            self.assertEqual(self.make(d).json("/data.json?v=1")["rows"][0][1], "BTC")
        self.assertEqual(_Site.hits, ["/data.json?v=1"])
        self.assertTrue(_Site.agents[-1].startswith("aktuari-mcp/"))

    def test_expired_cache_fetches_again(self):
        _Site.hits.clear()
        with tempfile.TemporaryDirectory() as d:
            self.make(d).fetch("/data.json")
            s = self.make(d)
            s.ttl = -1
            s.fetch("/data.json")
        self.assertEqual(len(_Site.hits), 2)

    def test_size_cap_and_404(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SumberError) as e:
                self.make(d, max_bytes=100).fetch("/big")
            self.assertEqual(e.exception.kind, "too_large")
            with self.assertRaises(SumberError) as e:
                self.make(d).fetch("/missing")
            self.assertEqual(e.exception.kind, "not_found")


if __name__ == "__main__":
    unittest.main()
