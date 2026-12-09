"""The examples a reader copies first: examples/ask.py runs a tool end to end; examples/mcp.json starts this server."""

import json
import subprocess
import sys
import unittest

from tests import bantu

ASK = bantu.AKAR / "examples" / "ask.py"


class TestExamples(unittest.TestCase):
    def test_ask_runs_a_tool_over_stdio(self):
        p = subprocess.run([sys.executable, str(ASK), "find_asset", '{"query": "PEPE", "limit": 2}'],
                           capture_output=True, text=True, env=bantu.env(), timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)
        self.assertEqual(out["query"], "PEPE")
        self.assertLessEqual(len(out["candidates"]), 2)
        self.assertTrue(all("id" in c and "status" in c for c in out["candidates"]))

    def test_ask_exits_nonzero_on_tool_error(self):
        p = subprocess.run([sys.executable, str(ASK), "cohort_table", '{"dimension": "colour"}'],
                           capture_output=True, text=True, env=bantu.env(), timeout=60)
        self.assertEqual(p.returncode, 1)
        self.assertTrue(json.loads(p.stdout))

    def test_demo_script_runs_each_scene(self):
        for scene, expect in (("symbols", "find_asset"), ("odds", "asset_odds"), ("cohorts", "cohort_table")):
            p = subprocess.run([sys.executable, str(bantu.AKAR / "demo" / "show.py"), scene],
                               capture_output=True, text=True, env=bantu.env(), timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(f"$ {expect} ", p.stdout)

    def test_client_config_starts_this_module_without_a_key_value(self):
        srv = json.loads((bantu.AKAR / "examples" / "mcp.json").read_text(encoding="utf-8"))["mcpServers"]["aktuari"]
        self.assertEqual([srv["command"], *srv["args"]], ["python3", "-m", "aktuari_mcp"])
        self.assertEqual(srv["env"]["CMC_API_KEY"], "")

    @unittest.skipIf(sys.version_info < (3, 11), "tomllib is 3.11+")
    def test_package_metadata_points_at_the_repo_the_readmes_clone(self):
        import tomllib
        meta = tomllib.loads((bantu.AKAR / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(meta["dependencies"], [])
        repo = meta["urls"]["Repository"]
        for readme in ("README.md", "README.ms.md"):
            self.assertIn(f"git clone {repo}\n", (bantu.AKAR / readme).read_text(encoding="utf-8"), readme)
        self.assertTrue((bantu.AKAR / meta["readme"]).is_file())


    def test_server_version_matches_package_and_changelog(self):
        import re
        from aktuari_mcp import __version__
        toml = (bantu.AKAR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'^version = "([^"]+)"', toml, re.M).group(1), __version__)
        # the first released heading; an "## Unreleased" block above it (Keep a Changelog) is allowed
        top = re.search(r"^## (?!Unreleased)(\S+)", (bantu.AKAR / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
        self.assertEqual(top, __version__)


if __name__ == "__main__":
    unittest.main()
