"""Terminal demo: real tool calls through examples/ask.py, printed as short lines (used for the README images and video).

Usage: python3 demo/show.py symbols|odds|cohorts
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
import ask  # noqa: E402


def result(tool, args):
    print(f"\n$ {tool} {json.dumps(args)}")
    reply = ask.call(tool, args)
    if "error" in reply or reply["result"].get("isError"):
        sys.exit(f"  error: {reply}")
    return reply["result"]["structuredContent"]


def symbols():
    r = result("find_asset", {"query": "TRUMP", "limit": 3})
    print(f"  {r['same_symbol_count']} assets carry the symbol TRUMP (any letter case), snapshot {r['snapshot']}")
    for c in r["candidates"]:
        rank = f"rank {c['rank_now']}" if c["ranked_now"] else "not ranked"
        print(f"  id {c['id']:>6}  {c['name'][:28]:<28} {c['status']:<9} {c['chain'] or '-':<9} {rank}")


def odds():
    r = result("asset_odds", {"id": 24478})
    print(f"  {r['name']} ({r['symbol']}): {r['ranking']['sentence']}")
    print(f"  {r['cohort']['sentence']}")
    print(f"  {r['like_this']['sentence']}")


def cohorts():
    r = result("cohort_table", {"dimension": "year"})
    ms = r["milestone_months"]
    print(f"  Per {r['per']} assets first ranked in each year, still ranked after N months")
    print("  year " + "".join(f"{m:>6}" for m in ms))
    for row in r["rows"]:
        print(f"  {row['group']} " + "".join(f"{row['still_ranked'].get(str(m)) or '':>6}" for m in ms))


if __name__ == "__main__":
    {"symbols": symbols, "odds": odds, "cohorts": cohorts}[sys.argv[1] if len(sys.argv) > 1 else "symbols"]()
