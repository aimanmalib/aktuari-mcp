import csv
import unittest

from tests.bantu import LAMAN, call, server
from tests.test_asset_odds import client_data


def table(args, srv=None):
    res = call(srv or server(), "cohort_table", args)
    return res, res["structuredContent"]


def shares():
    with open(LAMAN / "data" / "shares.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Years(unittest.TestCase):
    def test_2018_and_2023_rows_match_client_data(self):
        years = client_data()["life"]["years"]
        res, out = table({"dimension": "year"})
        self.assertFalse(res["isError"])
        self.assertEqual([r["group"] for r in out["rows"]], sorted(years))
        rows = {r["group"]: r for r in out["rows"]}
        for y in ("2018", "2023"):
            curve = years[y]
            for m in (12, 24, 36, 60):
                want = curve[m] if m < len(curve) else None
                self.assertEqual(rows[y]["still_ranked"][str(m)], want, (y, m))
            self.assertEqual(rows[y]["months_observed"], len(curve) - 1)
        self.assertEqual(out["per"], 1000)
        self.assertTrue(out["snapshot"] and out["source_urls"])

    def test_one_year_gives_the_full_table(self):
        curve = client_data()["life"]["years"]["2018"]
        _, out = table({"dimension": "Year", "group": " 2018 "})
        self.assertEqual(len(out["rows"]), 1)
        t = out["table"]
        self.assertEqual([r["age_months"] for r in t], list(range(0, len(curve), 12)))
        # q = 1 - l(12)/l(0), computed here by hand from the fixture curve
        self.assertEqual(t[0]["left_within_next_12m_pct"], round(100 * (1 - curve[12] / curve[0]), 1))

    def test_young_cohort_has_null_milestones(self):
        _, out = table({"dimension": "year", "group": "2026"})
        self.assertIsNone(out["rows"][0]["still_ranked"]["60"])

    def test_unknown_year_lists_valid(self):
        res, out = table({"dimension": "year", "group": "1999"})
        self.assertTrue(res["isError"])
        self.assertEqual(out["error"], "unknown_group")
        self.assertIn("2018", out["message"])


class Shares(unittest.TestCase):
    def test_chain_rows_match_csv(self):
        want = {r["group"]: r for r in shares() if r["dimension"] == "chain"}
        res, out = table({"dimension": "chain"})
        self.assertFalse(res["isError"])
        self.assertEqual({r["group"] for r in out["rows"]}, set(want))
        ns = [r["n"] for r in out["rows"]]
        self.assertEqual(ns, sorted(ns, reverse=True))
        eth = next(r for r in out["rows"] if r["group"] == "ethereum")
        self.assertEqual(eth["n"], int(want["ethereum"]["n"]))
        self.assertAlmostEqual(eth["share_inactive"], float(want["ethereum"]["share_inactive"]))
        self.assertLessEqual(eth["lower_95"], eth["share_inactive"])
        self.assertLessEqual(eth["share_inactive"], eth["upper_95"])

    def test_small_group_has_no_rate(self):
        small = next(r for r in shares() if r["dimension"] == "quarter" and not r["share_inactive"])
        _, out = table({"dimension": "quarter", "group": small["group"]})
        self.assertEqual(len(out["rows"]), 1)
        self.assertIsNone(out["rows"][0]["share_inactive"])
        self.assertFalse(out["rows"][0]["enough_data"])

    def test_unknown_group_lists_valid(self):
        res, out = table({"dimension": "chain", "group": "nosuchchain"})
        self.assertTrue(res["isError"])
        self.assertIn("ethereum", out["message"])


class Errors(unittest.TestCase):
    def test_unknown_dimension_lists_valid(self):
        res, out = table({"dimension": "planet"})
        self.assertTrue(res["isError"])
        self.assertEqual(out["error"], "unknown_dimension")
        for d in ("year", "all", "quarter", "tag", "chain"):
            self.assertIn(d, out["message"])

    def test_bad_arguments(self):
        for args in ({}, {"dimension": ""}, {"dimension": 3}, {"dimension": "year", "group": 2021}):
            res, out = table(args)
            self.assertTrue(res["isError"], args)
            self.assertIn(out["error"], ("bad_dimension", "bad_group"))

    def test_malay_message(self):
        _, out = table({"dimension": "planet"}, server(AKTUARI_MCP_LANG="ms"))
        self.assertIn("Tiada dimensi", out["message"])


if __name__ == "__main__":
    unittest.main()
