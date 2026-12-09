import json
import re
import unittest

from aktuari_mcp import hayat
from tests.bantu import LAMAN, call, server


def client_data():
    html = (LAMAN / "aset" / "index.html").read_text()
    return json.loads(re.search(r'class="client-data"[^>]*>(.*?)</script>', html, re.S).group(1))


def life_row(aid):
    b = aid // client_data()["bucket"]
    return next(r for r in json.loads((LAMAN / "indeks" / "hayat" / f"{b}.json").read_text())["rows"] if r[0] == aid)


def odds(args, srv=None):
    res = call(srv or server(), "asset_odds", args)
    return res, res["structuredContent"]


class Arithmetic(unittest.TestCase):
    def test_cohort_table_by_hand(self):
        rows = hayat.cohort_table([1000, 800, 600, 300, 150], 2)
        self.assertEqual([r["age_months"] for r in rows], [0, 2, 4])
        self.assertEqual([r["still_ranked"] for r in rows], [1000, 600, 150])
        # q = 1 - l(x+2)/l(x): 1 - 600/1000 = 40 %, 1 - 150/600 = 75 %, no l(6) → unknown
        self.assertEqual([r["left_within_next_2m_pct"] for r in rows], [40.0, 75.0, None])

    def test_left_within_and_months(self):
        self.assertEqual(hayat.left_within([1000, 500, 400], 1, 1), 20.0)
        self.assertIsNone(hayat.left_within([1000, 500], 1, 1))
        self.assertEqual(hayat.add_months("2023-11", 3), "2024-02")
        self.assertEqual(hayat.months_shown([1, "a", "b", 10, "now", 0]), 9)
        self.assertEqual(hayat.months_shown([1, "a", "b", 10, "gone", 0]), 10)

    def test_history_best_and_last(self):
        h = hayat.history([7, "2024-11", "2025-03", 5, "gone", 0, [900, 0, 450, 700, 800]], 3)
        self.assertEqual((h["best_rank"], h["best_rank_month"]), (450, "2025-01"))
        self.assertEqual((h["last_rank"], h["last_rank_month"]), (800, "2025-03"))
        self.assertIsNone(h["rank_now"])
        self.assertEqual(h["recent"], [{"month": "2025-01", "rank": 450}, {"month": "2025-02", "rank": 700},
                                       {"month": "2025-03", "rank": 800}])


class AssetOdds(unittest.TestCase):
    def test_ranked_now_cohort_band_and_groups(self):
        res, s = odds({"id": 24478})
        self.assertFalse(res["isError"])
        cd, row = client_data(), life_row(24478)
        age = row[3] - 1
        self.assertEqual(s["ranking"]["state"], "now")
        self.assertEqual(s["ranking"]["months_ranked"], age)
        curve = cd["life"]["years"][row[1][:4]]
        self.assertEqual(s["cohort"]["still_ranked_at_age"], curve[age])
        self.assertEqual(s["cohort"]["table"][1]["still_ranked"], curve[12])
        self.assertAlmostEqual(s["cohort"]["table"][0]["left_within_next_12m_pct"], round(100 * (1 - curve[12] / 1000), 1))
        letter = json.loads((LAMAN / "indeks" / "p.json").read_text())["rows"]
        rank = next(r[6] for r in letter if r[0] == 24478)
        self.assertEqual(s["ranking"]["rank_now"], rank)
        b = cd["bands"]
        cell = b["cells"][f"{hayat.band(rank, b['ranks'])},{hayat.band(age, b['ages'])}"]
        self.assertEqual(s["like_this"]["left_within_window_pct"], float(cell[0]))
        self.assertEqual(s["like_this"]["assets"], int(cell[3].replace(",", "")))
        dims = {g["dimension"]: g for g in s["groups"]}
        self.assertEqual(set(dims), {"all", "quarter", "tag", "chain"})
        shares = (LAMAN / "data" / "shares.csv").read_text().splitlines()
        line = next(x for x in shares if x.startswith(f"chain,{dims['chain']['group']},"))
        self.assertEqual(dims["chain"]["n"], int(line.split(",")[2]))
        self.assertEqual(len(s["source_urls"]), 3)
        self.assertEqual(s["snapshot"], cd["date"])

    def test_gone_asset_has_rank_history(self):
        _, s = odds({"id": 24000})
        row = life_row(24000)
        self.assertEqual(s["ranking"]["state"], "gone")
        self.assertEqual(s["ranking"]["best_rank"], min(r for r in row[6] if r))
        self.assertEqual(s["ranking"]["recent"][-1]["month"], row[2])
        self.assertEqual(s["like_this"]["reason"], "not_ranked_now")

    def test_never_ranked_and_before_first_snapshot(self):
        _, s = odds({"id": 24012})
        self.assertEqual(s["ranking"]["state"], "never")
        self.assertIsNone(s["cohort"])
        self.assertEqual(s["cohort_missing_reason"], "never")
        _, s = odds({"id": 1})
        self.assertTrue(s["ranking"]["first_ranked_or_earlier"])
        self.assertEqual(s["cohort_missing_reason"], "before_first_snapshot")

    def test_query_ambiguous_needs_choice_not_error(self):
        res, s = odds({"query": "PEPE"})
        self.assertFalse(res["isError"])
        self.assertTrue(s["needs_choice"])
        self.assertEqual(s["candidates"][0]["id"], 24478)
        res, s = odds({"query": "24478"})
        self.assertEqual(s["id"], 24478)

    def test_errors(self):
        for args, key in (({"id": 999999}, "unknown_id"), ({}, "id_or_query"), ({"id": 0}, "bad_id"),
                          ({"id": True}, "bad_id"), ({"query": "zzzzqq"}, "no_match")):
            res, s = odds(args)
            self.assertTrue(res["isError"], args)
            self.assertEqual(s["error"], key)


if __name__ == "__main__":
    unittest.main()
