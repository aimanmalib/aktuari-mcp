"""Terminal demo: real tool calls through examples/ask.py, printed as short lines (used for the README images and video).

Usage: python3 demo/show.py symbols|odds|cohorts|live|eval
("live" makes one real CoinMarketCap call and needs CMC_API_KEY in the environment; the key is never printed.)
"""
import json
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "examples"))
import ask  # noqa: E402


def result(tool, args):
    print(f"\n$ {tool} {json.dumps(args)}")
    reply = ask.call(tool, args)
    if "error" in reply or reply["result"].get("isError"):
        sys.exit(f"  error: {reply}")
    return reply["result"]["structuredContent"]


def say(text, width=104):
    """Print an indented line, wrapped on spaces so the terminal never splits a word."""
    print(textwrap.fill(text, width, initial_indent="  ", subsequent_indent="    "))


def symbols():
    r = result("find_asset", {"query": "TRUMP", "limit": 3})
    print(f"  {r['same_symbol_count']} assets carry the symbol TRUMP (any letter case), snapshot {r['snapshot']}")
    for c in r["candidates"]:
        rank = f"rank {c['rank_now']}" if c["ranked_now"] else "not ranked"
        print(f"  id {c['id']:>6}  {c['name'][:28]:<28} {c['status']:<9} {c['chain'] or '-':<9} {rank}")


def odds():
    r = result("asset_odds", {"id": 24478})
    say(f"{r['name']} ({r['symbol']}): {r['ranking']['sentence']}")
    say(r["cohort"]["sentence"])
    say(r["like_this"]["sentence"])


def cohorts():
    r = result("cohort_table", {"dimension": "year"})
    ms = r["milestone_months"]
    print(f"  Per {r['per']} assets first ranked in each year, still ranked after N months")
    print("  year " + "".join(f"{m:>6}" for m in ms))
    for row in r["rows"]:
        print(f"  {row['group']} " + "".join(f"{row['still_ranked'].get(str(m)) or '':>6}" for m in ms))


def live():
    r = result("live_check", {"id": 35336})
    rc = r["receipt"]
    print(f"  GET {rc['url']}")
    print(f"  HTTP {rc['http_status']} · credit_count {rc['credit_count']} · {rc['elapsed_ms']} ms · {rc['checked_at']}")
    for field, cmp in r["compare"].items():
        mark = "same" if cmp["same"] else "DIFFERENT"
        print(f"  {field:<11} CMC {str(cmp['cmc']):<16} Aktuari {str(cmp['aktuari']):<16} {mark}")
    head, url = rc["curl"].rsplit(" ", 1)
    print(f"  replay: {head} \\\n            {url}")


def eval_line():
    s = json.loads((Path(__file__).resolve().parent.parent / "eval" / "summary.json").read_text())
    print(f"\n$ eval/summary.json   # {s['runs_with'] + s['runs_without']} runs, answer key snapshot {s['snapshot'][0]}")
    print(f"  agent WITH Aktuari MCP     {s['correct_with']:>2} of {s['runs_with']} correct")
    print(f"  same agent WITHOUT it      {s['correct_without']:>2} of {s['runs_without']} correct")


if __name__ == "__main__":
    {"symbols": symbols, "odds": odds, "cohorts": cohorts, "live": live, "eval": eval_line}[sys.argv[1] if len(sys.argv) > 1 else "symbols"]()
