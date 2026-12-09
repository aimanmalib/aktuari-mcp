"""Eval: the same numeric questions to `claude -p` with this MCP server as its only tool, and without any tool.

    python3 eval/truth.py          # answer key from the live site -> eval/truth.json
    python3 eval/run.py            # every run -> eval/runs/<id>.json, then eval/summary.json + docs/EVAL.md tables
    python3 eval/run.py --report   # rebuild summary.json and the docs tables from the run files only
    python3 eval/run.py --only q01 --models claude-haiku-5-5   # a subset (existing run files are kept)

Each run starts in a new temp folder (deleted after) with user settings and home instruction files not loaded, no
built-in tools (`--tools ''`), and `--strict-mcp-config`. With the tool, the only MCP server is `python3 -m aktuari_mcp`
from this repository; without it, the MCP list is empty. ANTHROPIC_API_KEY and CMC_API_KEY are removed from the child
environment, so `live_check` refuses without making a call and no eval run spends CMC credits.
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402
import report  # noqa: E402

ARMS = ("with_tool", "without_tool")


def load(name):
    return json.loads((HERE / name).read_text())


def child_env():
    env = dict(os.environ)
    for k in list(env):
        if k in ("ANTHROPIC_API_KEY", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT", "CMC_API_KEY") or \
                k.startswith(("CLAUDE_CODE_", "AKTUARI_MCP_")):
            del env[k]
    return env


def memory_excludes():
    home = pathlib.Path.home()
    config = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude"))
    return [str(home / "CLAUDE.md"), str(home / "AGENTS.md"), str(config / "CLAUDE.md")]


def jobs(cfg, questions, models, only):
    out = []
    for model in models:
        for q in questions:
            if only and q["id"] not in only:
                continue
            for arm in ARMS:
                for n in range(1, int(cfg["repeats"][arm]) + 1):
                    short = model.replace("claude-", "")
                    out.append({"id": f"{q['id']}-{short}-{arm.replace('_', '-')}-{n}", "q": q, "model": model,
                                "arm": arm, "repeat": n})
    return out


def transcript(events, max_chars):
    calls, answer = {}, ""
    for e in events:
        for c in (e.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if e.get("type") == "assistant" and c.get("type") == "tool_use":
                calls[c["id"]] = {"name": c.get("name", ""), "input": c.get("input"), "is_error": False, "text": ""}
            if e.get("type") == "user" and c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                body = c.get("content")
                text = body if isinstance(body, str) else "\n".join(
                    x.get("text", "") for x in body or [] if isinstance(x, dict))
                calls[c["tool_use_id"]].update(is_error=c.get("is_error") is True, text=text[:max_chars])
        if e.get("type") == "result" and isinstance(e.get("result"), str):
            answer = e["result"]
    return list(calls.values()), answer


def run_one(job, cfg, truth):
    q = job["q"]
    prompt = cfg["prompt"].replace("{question}", q["text"])
    work = pathlib.Path(tempfile.mkdtemp(prefix="aktuari-mcp-eval-"))
    try:
        argv = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", job["model"],
                "--tools", "", "--setting-sources", "project,local",
                "--settings", json.dumps({"claudeMdExcludes": memory_excludes()}),
                "--no-session-persistence", "--strict-mcp-config"]
        if job["arm"] == "with_tool":
            server = {"command": sys.executable, "args": ["-m", "aktuari_mcp"],
                      "env": {"PYTHONPATH": str(ROOT), "AKTUARI_MCP_LANG": "en"}}
            mcp = work / ".mcp-eval.json"
            mcp.write_text(json.dumps({"mcpServers": {cfg["server_name"]: server}}))
            argv += ["--mcp-config", str(mcp), "--allowedTools", f"mcp__{cfg['server_name']}"]
        else:
            argv += ["--mcp-config", json.dumps({"mcpServers": {}})]
        started = time.time()
        try:
            p = subprocess.run(argv, cwd=work, env=child_env(), capture_output=True, text=True,
                               timeout=cfg["run_timeout_seconds"])
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            out, err, code = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", None
        events = []
        for line in out.splitlines():
            if line.strip().startswith("{"):
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
        result = next((e for e in events if e.get("type") == "result"), None)
        failed = result is None or result.get("is_error") or code != 0
        calls, answer = transcript(events, cfg["tool_text_max_chars"])
        auto = (init.get("memory_paths") or {}).get("auto")
        if auto and work.name in auto:
            shutil.rmtree(pathlib.Path(auto.rstrip("/")).parent, ignore_errors=True)
        t = truth["answers"][q["id"]]
        return {
            "id": job["id"], "question": q["id"], "kind": q["kind"], "model_requested": job["model"],
            "model": init.get("model", job["model"]), "arm": job["arm"], "repeat": job["repeat"],
            "started_at": datetime.datetime.fromtimestamp(started, datetime.timezone.utc).isoformat(timespec="seconds"),
            "duration_ms": int((time.time() - started) * 1000),
            "error": ((result or {}).get("result") or err[-400:] or f"exit {code}") if failed else None,
            "init": {"apiKeySource": init.get("apiKeySource"), "claude_code_version": init.get("claude_code_version"),
                     "tools": init.get("tools", []), "mcp_servers": init.get("mcp_servers", [])},
            "num_turns": (result or {}).get("num_turns"),
            "tool_calls": calls,
            "answer": answer[-cfg["answer_max_chars"]:],
            "truth": t, "snapshot": truth["snapshot"],
            "score": None if failed else score.score_run(answer, t, q["kind"], cfg["tolerance"], calls,
                                                         cfg["server_name"]),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--models", nargs="*")
    a = ap.parse_args(argv)
    if not a.report:
        cfg, truth = load("eval.config.json"), load("truth.json")
        questions = load("questions.json")["questions"]
        todo = jobs(cfg, questions, a.models or cfg["models"], a.only)
        runs = HERE / "runs"
        runs.mkdir(exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=int(cfg["concurrency"])) as pool:
            for rec in pool.map(lambda j: run_one(j, cfg, truth), todo):
                (runs / f"{rec['id']}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
                s = rec["score"] or {}
                print(f"{rec['id']}: {'FAILED ' + str(rec['error'])[:80] if rec['error'] else ''}"
                      f"value={s.get('answer_value')} truth={rec['truth']} correct={s.get('correct')} "
                      f"tool={s.get('tool_called')}", file=sys.stderr, flush=True)
    report.write(HERE, ROOT / "docs" / "EVAL.md")


if __name__ == "__main__":
    main()
