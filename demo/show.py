"""Terminal demo: real tool calls through examples/ask.py, printed as short lines (used for the README images and video).

Usage: python3 demo/show.py symbols|odds|cohorts|live|eval|agent
("live" makes one real CoinMarketCap call and needs CMC_API_KEY in the environment; the key is never printed.
"agent" replays two recorded eval runs named in demo/video.json; it makes no call at all.)
"""
import json
import re
import sys
import textwrap
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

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


def agent_runs(cfg_path=REPO / "demo" / "video.json"):
    """The agent scene's settings: the two run files (without / with the server) and the pauses, from video.json."""
    scene = next(s for s in json.loads(Path(cfg_path).read_text())["scenes"] if s["id"] == "agent")
    runs = {arm: json.loads((REPO / path).read_text()) for arm, path in scene["runs"].items()}
    return runs, scene.get("pauses", {})


def answer_line(run):
    return re.findall(r"^ANSWER: *(\S+)", run["answer"], re.M)[-1]


def agent_panel(run, width):
    """Lines for one column: the tool calls the agent made, one sentence of its reply, then its ANSWER line.
    The stored tool output is cut short in the run file, so the count is read from its text, not parsed as JSON."""
    lines = []
    for c in run["tool_calls"]:
        lines.append(f"> {c['name'].split('__')[-1]} {json.dumps(c['input'])}")
        lines += [f"  {k}: {v}" for k, v in re.findall(r'"(same_symbol_count)":(\d+)', c["text"])[:1]]
    if not run["tool_calls"]:
        lines.append("> no tools: it answers from memory")
    said = [x for x in re.split(r"(?<=[.!?])\s+", run["answer"]) if "estimate" in x or "**" in x]
    for x in said[:1]:
        x = x.replace("**", "").split(" (source:")[0].strip().rstrip(".")
        lines += textwrap.wrap(f'"{x}."', width)
    return lines


def agent(cfg_path=REPO / "demo" / "video.json", pause=True):
    runs, pauses = agent_runs(cfg_path)
    wait = (lambda k: time.sleep(pauses.get(k, 0))) if pause else (lambda k: None)
    off, on = runs["without"], runs["with"]
    q = json.loads((REPO / "eval" / "questions.json").read_text())
    text = next(x["text"] for x in q["questions"] if x["id"] == off["question"])
    eval_line()
    wait("question")
    print(f"$ eval/runs/{off['id']}.json  eval/runs/{on['id']}.json")
    say(f"{off['question']} ({off['model']}): {text}")
    wait("question")
    w = 52
    print(f"\n  {'WITHOUT the server':<{w}}  WITH Aktuari MCP")
    left, right = agent_panel(off, w), agent_panel(on, w)
    n = max(len(left), len(right))
    left, right = ([*x, *[""] * (n - len(x)), "", f"ANSWER: {answer_line(r)}"] for x, r in ((left, off), (right, on)))
    for i in range(max(len(left), len(right))):
        a = left[i] if i < len(left) else ""
        b = right[i] if i < len(right) else ""
        print(f"  {a:<{w}}  {b}")
        wait("line")
    print(f"\n  answer key: {off['truth']} (snapshot {off['snapshot']})")


def eval_line():
    s = json.loads((Path(__file__).resolve().parent.parent / "eval" / "summary.json").read_text())
    print(f"\n$ eval/summary.json   # {s['runs_with'] + s['runs_without']} runs, answer key snapshot {s['snapshot'][0]}")
    print(f"  agent WITH Aktuari MCP     {s['correct_with']:>2} of {s['runs_with']} correct")
    print(f"  same agent WITHOUT it      {s['correct_without']:>2} of {s['runs_without']} correct")


if __name__ == "__main__":
    {"symbols": symbols, "odds": odds, "cohorts": cohorts, "live": live, "eval": eval_line, "agent": agent}[sys.argv[1] if len(sys.argv) > 1 else "symbols"]()
