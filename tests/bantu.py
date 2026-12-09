"""Test helpers: the recorded site copy (tests/fixtures/laman) and a real stdio MCP client over a subprocess."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

_CACHE = tempfile.TemporaryDirectory(prefix="akmcp-ujian-")  # removed when the test run ends

AKAR = pathlib.Path(__file__).resolve().parent.parent
LAMAN = AKAR / "tests" / "fixtures" / "laman"


def env(**extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("AKTUARI_MCP_", "CMC_API_KEY"))}
    e["AKTUARI_MCP_BASE"] = LAMAN.as_uri()
    e["AKTUARI_MCP_CACHE"] = _CACHE.name
    e.update(extra)
    return e


def server(**extra):
    """An in-process server on the recorded site copy."""
    from aktuari_mcp import config
    from aktuari_mcp.stdio import Server

    e = env(**extra)
    return Server(config.load(e), environ=e)


def call(srv, name, args, mid=1):
    reply = srv.handle({"jsonrpc": "2.0", "id": mid, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return reply["result"]


def stdio_session(messages, **extra):
    """Run `python3 -m aktuari_mcp`, send messages (one per line; a str is sent as is), return (replies, stderr, rc)."""
    data = "".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)
    p = subprocess.run([sys.executable, "-m", "aktuari_mcp"], input=data, capture_output=True, text=True,
                       cwd=AKAR, env=env(**extra), timeout=60)
    return [json.loads(line) for line in p.stdout.splitlines() if line.strip()], p.stderr, p.returncode
