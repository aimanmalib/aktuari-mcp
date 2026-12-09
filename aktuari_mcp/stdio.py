"""MCP over stdio: one JSON-RPC 2.0 message per line on stdin/stdout. stdout carries JSON-RPC only; logs go to stderr."""

import json
import os
import sys
import traceback

from . import __version__, config, tools
from .sumber import Sumber, SumberError, log
from .teks import Teks


class Context:
    """What a tool needs: settings, text, the site client, and the site's own page data (read once)."""

    ToolError = tools.ToolError
    SumberError = SumberError

    def __init__(self, cfg, environ=None):
        self.cfg = cfg
        self.environ = os.environ if environ is None else environ
        self.teks = Teks(cfg["lang"])
        self.sumber = Sumber(cfg)
        self.live_calls = 0  # live CMC calls made by this process (cmc.max_live_calls)
        self._pages = {}

    def _page(self, page, cls):
        if (page, cls) not in self._pages:
            self._pages[(page, cls)] = self.sumber.page_data(page, cls)
        return self._pages[(page, cls)]

    def search_data(self):
        return self._page(self.cfg["site"]["search_page"], "search-data")

    def asset_data(self):
        return self._page(self.cfg["site"]["asset_page"], "client-data")

    def public_url(self, asset_id):
        return self.sumber.url(self.cfg["site"]["public_asset_url"].replace("{id}", str(asset_id)))


class Server:
    def __init__(self, cfg, environ=None):
        self.cfg = cfg
        self.ctx = Context(cfg, environ)

    def handle(self, msg):
        """One request or notification → a response dict, or None for notifications."""
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
            return _error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
        method, mid = msg["method"], msg.get("id")
        if "id" not in msg:
            return None  # notifications (notifications/initialized, cancelled, …) need no answer
        params = msg.get("params") or {}
        if method == "initialize":
            return _ok(mid, self.initialize(params))
        if method == "ping":
            return _ok(mid, {})
        if method == "tools/list":
            return _ok(mid, {"tools": [m.schema(self.ctx) for m in tools.MODULES]})
        if method == "tools/call":
            return self.call(mid, params)
        return _error(mid, -32601, f"Method not found: {method}")

    def initialize(self, params):
        known = self.cfg["protocol_versions"]
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if asked in known else known[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": self.cfg["server"]["name"], "title": self.cfg["server"]["title"],
                           "version": __version__},
            "instructions": self.ctx.teks.get("instructions"),
        }

    def call(self, mid, params):
        name = params.get("name")
        mod = tools.BY_NAME.get(name)
        if mod is None:
            return _error(mid, -32602, f"Unknown tool: {name}")
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            return _error(mid, -32602, "arguments must be an object")
        t = self.ctx.teks
        try:
            data = mod.run(args, self.ctx)
            return _ok(mid, tools.result(data, isinstance(data, dict) and data.get("error") is not None))
        except tools.ToolError as e:
            return _ok(mid, tools.result({"error": e.key, "message": t.get("errors." + e.key, **e.values)}, True))
        except SumberError as e:
            log(f"{name}: {e}")
            return _ok(mid, tools.result({"error": e.kind, "message": t.get("errors." + e.kind)}, True))
        except Exception:  # never let a tool bug reach stdout as anything but a tool error
            log(traceback.format_exc())
            return _ok(mid, tools.result({"error": "internal", "message": t.get("errors.internal")}, True))


def _ok(mid, res):
    return {"jsonrpc": "2.0", "id": mid, "result": res}


def _error(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def main(stdin=None, stdout=None):
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    server = Server(config.load())
    log(f"ready (site {server.cfg['site']['base']}, lang {server.cfg['lang']})")
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply = _error(None, -32700, "Parse error")
        else:
            reply = server.handle(msg)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0
