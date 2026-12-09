import json
import unittest

from tests.bantu import LAMAN, call, server


def found(args, **env):
    res = call(server(**env), "find_asset", args)
    return res, res["structuredContent"]


class FindAsset(unittest.TestCase):
    def test_exact_symbol_ranked_first_and_ambiguous(self):
        res, s = found({"query": "pepe", "limit": 50})
        self.assertFalse(res["isError"])
        rows = json.loads((LAMAN / "indeks" / "p.json").read_text())["rows"]
        same = [r for r in rows if r[1].lower() == "pepe"]
        self.assertGreaterEqual(len(same), 2)
        self.assertTrue(s["ambiguous"])
        self.assertEqual(s["same_symbol_count"], len(same))
        best = min((r for r in same if r[6] > 0), key=lambda r: r[6])
        self.assertEqual(s["candidates"][0]["id"], best[0])
        self.assertTrue(s["candidates"][0]["ambiguous"])
        ranks = [c["rank_now"] for c in s["candidates"] if c["match"] == "symbol" and c["ranked_now"]]
        self.assertEqual(ranks, sorted(ranks))
        # every ranked exact match comes before every unranked one
        flags = [c["ranked_now"] for c in s["candidates"] if c["match"] == "symbol"]
        self.assertEqual(flags, sorted(flags, reverse=True))
        self.assertTrue(s["candidates"][0]["url"].endswith(f"?id={best[0]}"))
        self.assertTrue(s["source_urls"])

    def test_text_mirrors_structured_content(self):
        res, s = found({"query": "SOL", "limit": 2})
        self.assertEqual(json.loads(res["content"][0]["text"]), s)
        self.assertEqual(s["shown"], 2)

    def test_untracked_asset_is_found(self):
        rows = json.loads((LAMAN / "indeks" / "p.json").read_text())["rows"]
        target = next(r for r in rows if r[3] == "untracked")
        _, s = found({"query": target[2], "limit": 50})
        hit = [c for c in s["candidates"] if c["id"] == target[0]]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]["status"], "untracked")
        self.assertFalse(hit[0]["ranked_now"])

    def test_numeric_query_resolves_the_id_first(self):
        _, s = found({"query": "24478"})
        self.assertEqual(s["candidates"][0]["id"], 24478)
        self.assertEqual(s["candidates"][0]["match"], "id")

    def test_bad_input_is_a_tool_error(self):
        for args in ({"query": "   "}, {}, {"query": 5}, {"query": "pepe", "limit": 0}, {"query": "x" * 200}):
            res = call(server(), "find_asset", args)
            self.assertTrue(res["isError"], args)
            self.assertTrue(res["structuredContent"]["message"])

    def test_error_message_follows_language(self):
        en = call(server(), "find_asset", {"query": ""})["structuredContent"]["message"]
        ms = call(server(AKTUARI_MCP_LANG="ms"), "find_asset", {"query": ""})["structuredContent"]["message"]
        self.assertNotEqual(en, ms)

    def test_no_match_is_not_an_error(self):
        res, s = found({"query": "pepezzzz"})
        self.assertFalse(res["isError"])
        self.assertEqual(s["candidates"], [])
        self.assertTrue(s["note"])

    def test_missing_shard_and_unreachable_site(self):
        res, s = found({"query": "zzz"})  # no z.json in the recorded copy = no candidates, not a crash
        self.assertFalse(res["isError"])
        res = call(server(AKTUARI_MCP_BASE="http://127.0.0.1:9"), "find_asset", {"query": "pepe"})
        self.assertTrue(res["isError"])
        self.assertEqual(res["structuredContent"]["error"], "unreachable")


if __name__ == "__main__":
    unittest.main()
