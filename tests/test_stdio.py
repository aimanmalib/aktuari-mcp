import unittest

from tests.bantu import server, stdio_session

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "ujian", "version": "0"}}}


class StdioCycle(unittest.TestCase):
    def test_full_cycle_over_a_real_subprocess(self):
        out, err, rc = stdio_session([
            INIT,
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "find_asset", "arguments": {"query": "PEPE", "limit": 3}}},
        ])
        self.assertEqual(rc, 0, err)
        self.assertEqual([m["id"] for m in out], [1, 2, 3])  # nothing for the notification, nothing else on stdout
        self.assertTrue(all(m["jsonrpc"] == "2.0" for m in out))
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", out[0]["result"]["capabilities"])
        names = [t["name"] for t in out[1]["result"]["tools"]]
        self.assertLessEqual({"find_asset", "asset_odds", "cohort_table", "live_check"}, set(names))
        for t in out[1]["result"]["tools"]:
            self.assertTrue(t["description"])
            self.assertEqual(t["inputSchema"]["type"], "object")
        res = out[2]["result"]
        self.assertFalse(res["isError"])
        self.assertEqual(res["structuredContent"]["candidates"][0]["symbol"], "PEPE")
        self.assertEqual(res["content"][0]["type"], "text")
        self.assertIn("ready", err)  # logs go to stderr

    def test_parse_error_and_unknown_method_stay_json_rpc(self):
        out, err, rc = stdio_session(["not json", {"jsonrpc": "2.0", "id": 9, "method": "nope"}])
        self.assertEqual(rc, 0, err)
        self.assertEqual(out[0]["error"]["code"], -32700)
        self.assertEqual(out[1]["error"]["code"], -32601)


class Handshake(unittest.TestCase):
    def test_unknown_protocol_version_gets_the_newest_known(self):
        srv = server()
        r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}})
        self.assertEqual(r["result"]["protocolVersion"], srv.cfg["protocol_versions"][0])

    def test_ping_and_unknown_tool(self):
        srv = server()
        self.assertEqual(srv.handle({"jsonrpc": "2.0", "id": 1, "method": "ping"})["result"], {})
        r = srv.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "x", "arguments": {}}})
        self.assertEqual(r["error"]["code"], -32602)

    def test_language_switch_reads_locales(self):
        en = server().handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
        ms = server(AKTUARI_MCP_LANG="ms").handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
        self.assertEqual([t["name"] for t in en], [t["name"] for t in ms])
        self.assertNotEqual(en[0]["description"], ms[0]["description"])


if __name__ == "__main__":
    unittest.main()
