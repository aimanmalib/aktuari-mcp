"""Eval scoring and the answer key: the key (eval/truth.py, its own code path) agrees with the tools on the fixture."""

import json
import sys
import unittest

from tests import bantu

sys.path.insert(0, str(bantu.AKAR / "eval"))
import report  # noqa: E402
import score  # noqa: E402
import truth  # noqa: E402

TOL = json.loads((bantu.AKAR / "eval" / "eval.config.json").read_text())["tolerance"]


class ParseAnswer(unittest.TestCase):
    def test_last_answer_line_wins(self):
        self.assertEqual(score.parse_answer("ANSWER: 5\nmore\nANSWER: 1,234"), 1234.0)

    def test_units_and_markup_ignored(self):
        self.assertEqual(score.parse_answer("**ANSWER:** 10.6%"), 10.6)
        self.assertEqual(score.parse_answer("answer: id #24478"), 24478.0)

    def test_missing_line_is_none(self):
        self.assertIsNone(score.parse_answer("The answer is 42."))
        self.assertIsNone(score.parse_answer("ANSWER: unknown"))
        self.assertIsNone(score.parse_answer(None))


class Tolerance(unittest.TestCase):
    def test_ids_and_counts_exact(self):
        self.assertTrue(score.correct(24478, 24478, TOL["id"]))
        self.assertFalse(score.correct(24479, 24478, TOL["id"]))
        self.assertFalse(score.correct(62, 63, TOL["count"]))

    def test_per_1000_and_months_within_one(self):
        self.assertTrue(score.correct(386, 387, TOL["per_1000"]))
        self.assertFalse(score.correct(385, 387, TOL["per_1000"]))
        self.assertTrue(score.correct(44, 43, TOL["months"]))
        self.assertFalse(score.correct(45, 43, TOL["months"]))

    def test_pct_relative_or_absolute(self):
        self.assertTrue(score.correct(10.6, 10.61, TOL["pct"]))
        self.assertTrue(score.correct(3.5, 3.4, TOL["pct"]))
        self.assertFalse(score.correct(3.6, 3.4, TOL["pct"]))
        self.assertFalse(score.correct(None, 3.4, TOL["pct"]))

    def test_score_run_counts_only_this_server(self):
        calls = [{"name": "mcp__aktuari__find_asset"}, {"name": "mcp__other__x"}]
        s = score.score_run("ANSWER: 7", 7, "count", TOL, calls, "aktuari")
        self.assertEqual((s["correct"], s["tool_called"], s["tools_used"]), (True, True, ["find_asset"]))
        self.assertFalse(score.score_run("ANSWER: 7", 7, "count", TOL, calls[1:], "aktuari")["tool_called"])


class KeyAgreesWithTools(unittest.TestCase):
    """Two code paths over the same recorded files must give the same numbers."""

    @classmethod
    def setUpClass(cls):
        cls.site = truth.Site(bantu.LAMAN.as_uri())
        cls.srv = bantu.server()

    def tool(self, name, args):
        return bantu.call(self.srv, name, args)["structuredContent"]

    def test_symbol_id_and_count(self):
        out = self.tool("find_asset", {"query": "PEPE"})
        self.assertEqual(truth.k_best_ranked_id(self.site, "PEPE"), out["candidates"][0]["id"])
        self.assertEqual(truth.k_same_symbol_count(self.site, "PEPE"), out["same_symbol_count"])

    def test_count_questions_say_the_key_ignores_letter_case(self):
        # the key and find_asset both match symbols case-insensitively, so the question text must say so
        qs = json.loads((bantu.AKAR / "eval" / "questions.json").read_text())["questions"]
        counts = [q for q in qs if q["truth"]["kind"] == "same_symbol_count"]
        self.assertTrue(counts)
        for q in counts:
            self.assertIn("any letter case", q["text"], q["id"])
            self.assertNotIn("exactly", q["text"], q["id"])

    def test_months_ranked(self):
        out = self.tool("asset_odds", {"id": 24478})
        self.assertEqual(truth.k_months_ranked(self.site, 24478), out["ranking"]["months_ranked"])

    def test_year_table(self):
        rows = self.tool("cohort_table", {"dimension": "year", "group": "2018"})["rows"]
        self.assertEqual(truth.k_still_ranked(self.site, 2018, 24), rows[0]["still_ranked"]["24"])

    def test_inactive_share(self):
        row = self.tool("cohort_table", {"dimension": "chain", "group": "ethereum"})["rows"][0]
        self.assertAlmostEqual(truth.k_inactive_share_pct(self.site, "chain", "ethereum"),
                               row["share_inactive"] * 100, places=1)

    def test_compute_records_snapshot(self):
        qs = [{"id": "a", "truth": {"kind": "same_symbol_count", "args": ["PEPE"]}}]
        out = truth.compute(self.site, qs)
        self.assertTrue(out["snapshot"])
        self.assertIsInstance(out["answers"]["a"], int)


class Summary(unittest.TestCase):
    def run_rec(self, arm, ok, tool, error=None):
        sc = None if error else {"correct": ok, "tool_called": tool, "has_answer_line": True, "tools_used": [],
                                 "answer_value": 1}
        return {"id": f"x-{arm}", "question": "q01", "model_requested": "m", "model": "m", "arm": arm, "error": error,
                "truth": 1, "snapshot": "s", "init": {"claude_code_version": "v", "apiKeySource": "none"}, "score": sc}

    def test_counts(self):
        runs = [self.run_rec("with_tool", True, True), self.run_rec("with_tool", False, False),
                self.run_rec("without_tool", False, False), self.run_rec("without_tool", False, False, "boom")]
        s = report.summarize(runs)
        self.assertEqual((s["runs_with"], s["runs_without"], s["correct_with"], s["correct_without"]), (2, 2, 1, 0))
        self.assertEqual((s["tool_called_with"], s["failed_without"]), (1, 1))
        self.assertEqual(s["by_question"]["q01"]["with"], [1, 2])

    def test_empty_markers_filled_and_refill_is_stable(self):
        doc = "a\n<!-- summary:start -->\n<!-- summary:end -->\nb\n"
        once = report._put(doc, "summary", "X\nY")
        self.assertEqual(once, "a\n<!-- summary:start -->\nX\nY\n<!-- summary:end -->\nb\n")
        self.assertEqual(report._put(once, "summary", "X\nY"), once)


if __name__ == "__main__":
    unittest.main()
