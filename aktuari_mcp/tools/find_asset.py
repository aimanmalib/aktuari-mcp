"""find_asset: resolve a symbol, name or CoinMarketCap id to candidate assets from the site's search index."""

import re

NAME = "find_asset"


def schema(ctx):
    t, c = ctx.teks, ctx.cfg["find_asset"]
    return {
        "name": NAME,
        "title": t.get("tools.find_asset.title"),
        "description": t.get("tools.find_asset.description"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": t.get("tools.find_asset.query"), "minLength": 1,
                          "maxLength": c["max_query_length"]},
                "limit": {"type": "integer", "description": t.get("tools.find_asset.limit"), "minimum": 1,
                          "maximum": c["max_limit"], "default": c["default_limit"]},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    }


def _shard(q):
    first = q[0]
    return first if re.fullmatch(r"[a-z0-9]", first) else "other"


def _rate(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _candidate(row, ctx):
    rank = row[6] if len(row) > 6 and isinstance(row[6], int) else 0
    return {
        "id": row[0],
        "symbol": row[1],
        "name": row[2],
        "status": row[3],
        "date_added": row[4] or None,
        "chain": row[5] or None,
        "ranked_now": rank > 0,
        "rank_now": rank or None,
        "last_ranked_month": (row[7] if len(row) > 7 else "") or None,
        "exit_within_12m_pct": _rate(row[8]) if len(row) > 8 else None,
        "url": ctx.public_url(row[0]),
    }


def _order_key(row, q, status_order):
    sym, name = row[1].lower(), row[2].lower()
    rank = row[6] if isinstance(row[6], int) and row[6] > 0 else float("inf")
    return (
        0 if q in (sym, name) else 1,
        0 if rank != float("inf") else 1,
        rank,
        status_order.get(row[3], len(status_order)),
        0 if sym.startswith(q) else 1,
        row[4] or "9999",
        row[0],
    )


def by_id(asset_id, ctx):
    """(row, path): the id index row (id, symbol, name, status, birth, last, quarter, tag, chain) or None."""
    data = ctx.asset_data()
    path = data["index"].replace("{bucket}", str(asset_id // int(data["bucket"])))
    try:
        rows = ctx.sumber.json(path).get("rows", [])
    except ctx.SumberError as e:
        if e.kind == "not_found":
            return None, path
        raise
    return next((r for r in rows if r[0] == asset_id), None), path


def search(q, ctx):
    data = ctx.search_data()
    path = data["index"].replace("{key}", _shard(q))
    try:
        rows = ctx.sumber.json(path).get("rows", [])
    except ctx.SumberError as e:
        if e.kind == "not_found":
            return [], path
        raise
    found = [r for r in rows if r[1].lower().startswith(q) or r[2].lower().startswith(q)]
    order = {s: i for i, s in enumerate(ctx.cfg["find_asset"]["status_order"])}
    found.sort(key=lambda r: _order_key(r, q, order))
    return found, path


def run(args, ctx):
    c = ctx.cfg["find_asset"]
    raw = args.get("query")
    if not isinstance(raw, str) or not raw.strip():
        raise ctx.ToolError("empty_query")
    raw = raw.strip()
    if len(raw) > c["max_query_length"]:
        raise ctx.ToolError("query_too_long", max=c["max_query_length"])
    limit = args.get("limit", c["default_limit"])
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= c["max_limit"]:
        raise ctx.ToolError("bad_limit", max=c["max_limit"])
    q = raw.lower()
    sources = []
    id_match = None
    if q.isdigit() and len(q) <= 9:
        row, path = by_id(int(q), ctx)
        sources.append(ctx.sumber.url(path))
        if row:
            id_match = {"id": row[0], "symbol": row[1], "name": row[2], "status": row[3], "date_added": row[4] or None,
                        "match": "id", "url": ctx.public_url(row[0])}
    found, path = search(q, ctx)
    sources.append(ctx.sumber.url(path))
    exact_sym = [r for r in found if r[1].lower() == q]
    cands = []
    for r in found[:limit]:
        cand = _candidate(r, ctx)
        cand["match"] = "symbol" if r[1].lower() == q else "name" if r[2].lower() == q else "prefix"
        cand["ambiguous"] = len(exact_sym) > 1 and r[1].lower() == q
        cands.append(cand)
    if id_match:
        cands = [id_match] + [x for x in cands if x["id"] != id_match["id"]][: limit - 1]
    out = {
        "query": raw,
        "snapshot": ctx.asset_data().get("date"),
        "total_matches": len(found) + (1 if id_match and all(r[0] != id_match["id"] for r in found) else 0),
        "shown": len(cands),
        "same_symbol_count": len(exact_sym),
        "ambiguous": len(exact_sym) > 1,
        "candidates": cands,
        "note": ctx.teks.get("notes.find_asset_ambiguous", n=len(exact_sym)) if len(exact_sym) > 1 else None,
        "source_urls": sources,
    }
    if not cands:
        out["note"] = ctx.teks.get("notes.find_asset_none", q=raw)
    return out
