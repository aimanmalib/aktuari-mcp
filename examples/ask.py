"""Smallest MCP client for this server: start it, handshake, call one tool, print the result.

Usage (from the repository folder):
    python3 examples/ask.py find_asset '{"query": "TRUMP", "limit": 3}'
    python3 examples/ask.py cohort_table '{"dimension": "year", "group": "2021"}'
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def call(tool, args):
    """Start the server, run one tools/call, return the JSON-RPC reply (dict with "result" or "error")."""
    env = dict(os.environ, PYTHONPATH=str(REPO))
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "ask", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}},
    ]
    feed = "".join(json.dumps(m) + "\n" for m in msgs)
    out = subprocess.run([sys.executable, "-m", "aktuari_mcp"], input=feed, capture_output=True,
                         text=True, env=env, timeout=120).stdout
    return next(json.loads(line) for line in out.splitlines() if json.loads(line).get("id") == 2)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    reply = call(argv[1], json.loads(argv[2]) if len(argv) > 2 else {})
    if "error" in reply:
        sys.exit(json.dumps(reply["error"], indent=1))
    result = reply["result"]
    print(json.dumps(result.get("structuredContent", result), indent=1, ensure_ascii=False))
    return 1 if result.get("isError") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
