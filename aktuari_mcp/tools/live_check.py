"""live_check: one live CoinMarketCap /v2/cryptocurrency/info call for an id, compared with Aktuari's record.

The key comes from the environment variable named in config (cmc.key_env) and is sent only as a request header.
It never appears in the result, the receipt or the log: the receipt's curl line names the variable, not its value.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..sumber import log
from . import find_asset

NAME = "live_check"


def schema(ctx):
    t = ctx.teks
    return {
        "name": NAME,
        "title": t.get("tools.live_check.title"),
        "description": t.get("tools.live_check.description", max=ctx.cfg["cmc"]["max_live_calls"]),
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "integer", "description": t.get("tools.live_check.id"), "minimum": 1}},
            "required": ["id"],
            "additionalProperties": False,
        },
    }


def _get(url, headers, timeout):
    """(http_status, parsed JSON body or None, elapsed_ms). HTTP errors still return CMC's JSON status body."""
    req = urllib.request.Request(url, headers=headers)
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    elapsed = round((time.monotonic() - t0) * 1000)
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        body = None
    return code, body if isinstance(body, dict) else None, elapsed


def _cmc_record(body, aid):
    data = (body or {}).get("data") or {}
    item = data.get(str(aid)) if isinstance(data, dict) else None
    if isinstance(item, list):  # /v2 keys by id; some symbol queries return lists
        item = item[0] if item else None
    if not isinstance(item, dict):
        return None
    platform = item.get("platform") or None
    return {
        "id": item.get("id"),
        "symbol": item.get("symbol"),
        "name": item.get("name"),
        "slug": item.get("slug"),
        "category": item.get("category"),
        "date_added": (item.get("date_added") or "")[:10] or None,
        "platform": {"name": platform.get("name"), "slug": platform.get("slug"),
                     "token_address": platform.get("token_address")} if isinstance(platform, dict) else None,
    }


def _compare(cmc, row, fields):
    if row is None or cmc is None:
        return None
    ours = {"symbol": row[1], "name": row[2], "date_added": row[4] or None}
    out = {}
    for f in fields:
        out[f] = {"cmc": cmc.get(f), "aktuari": ours.get(f), "same": cmc.get(f) == ours.get(f)}
    return out


def run(args, ctx):
    c = ctx.cfg["cmc"]
    aid = args.get("id")
    if not isinstance(aid, int) or isinstance(aid, bool) or aid < 1:
        raise ctx.ToolError("bad_id")
    key = ctx.environ.get(c["key_env"], "").strip()
    if not key:
        raise ctx.ToolError("no_cmc_key", env=c["key_env"])
    if ctx.live_calls >= int(c["max_live_calls"]):
        raise ctx.ToolError("live_limit", max=c["max_live_calls"])
    ctx.live_calls += 1
    url = c["base"] + c["info_endpoint"] + "?" + urllib.parse.urlencode({"id": aid})
    headers = {c["key_header"]: key, "Accept": "application/json", "User-Agent": ctx.cfg["http"]["user_agent"]}
    try:
        code, body, elapsed = _get(url, headers, float(c["timeout_seconds"]))
    except (urllib.error.URLError, OSError) as e:
        log(f"live_check: {type(e).__name__}")
        raise ctx.ToolError("cmc_unreachable") from None
    status = (body or {}).get("status") or {}
    receipt = {
        "method": "GET",
        "url": url,
        "curl": f"curl -sS -H \"{c['key_header']}: ${c['key_env']}\" '{url}'",
        "http_status": code,
        "credit_count": status.get("credit_count"),
        "elapsed_ms": elapsed,
        "timestamp": status.get("timestamp"),
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    log(f"live_check id={aid} http={code} credits={receipt['credit_count']} ({ctx.live_calls}/{c['max_live_calls']})")
    cmc = _cmc_record(body, aid)
    try:
        row, _ = find_asset.by_id(aid, ctx)
    except ctx.SumberError:
        row = None
    out = {
        "id": aid,
        "ok": code == 200 and cmc is not None,
        "cmc": cmc,
        "aktuari": {"symbol": row[1], "name": row[2], "status": row[3], "date_added": row[4] or None,
                    "url": ctx.public_url(aid)} if row else None,
        "compare": _compare(cmc, row, c["compare_fields"]),
        "cmc_error": str(status.get("error_message") or "").replace(key, "***") or None,
        "receipt": receipt,
        "live_calls_left": int(c["max_live_calls"]) - ctx.live_calls,
    }
    if code != 200:
        out["error"] = "cmc_http"
        out["message"] = ctx.teks.get("errors.cmc_http", code=code)
    return out
