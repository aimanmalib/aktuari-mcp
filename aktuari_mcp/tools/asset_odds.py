"""asset_odds: how long one asset has held a CoinMarketCap rank, and how long assets like it usually last.

Everything is read from the site's published files: the id index and life index named in the asset page's
"client-data", and the group shares CSV. The arithmetic follows the site's own /static/asset-client.js.
"""

from .. import hayat
from . import find_asset

NAME = "asset_odds"


def schema(ctx):
    t = ctx.teks
    return {
        "name": NAME,
        "title": t.get("tools.asset_odds.title"),
        "description": t.get("tools.asset_odds.description"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": t.get("tools.asset_odds.id"), "minimum": 1},
                "query": {"type": "string", "description": t.get("tools.asset_odds.query"), "minLength": 1,
                          "maxLength": ctx.cfg["find_asset"]["max_query_length"]},
            },
            "additionalProperties": False,
        },
    }


def _resolve(args, ctx):
    """(id, None) when the asset is known, or (None, needs_choice result) when the query names several."""
    aid = args.get("id")
    if aid is not None:
        if not isinstance(aid, int) or isinstance(aid, bool) or aid < 1:
            raise ctx.ToolError("bad_id")
        return aid, None
    q = args.get("query")
    if not isinstance(q, str) or not q.strip():
        raise ctx.ToolError("id_or_query")
    q = q.strip().lower()
    if len(q) > ctx.cfg["find_asset"]["max_query_length"]:
        raise ctx.ToolError("query_too_long", max=ctx.cfg["find_asset"]["max_query_length"])
    if q.isdigit() and len(q) <= 9:
        return int(q), None
    found, path = find_asset.search(q, ctx)
    exact = [r for r in found if q in (r[1].lower(), r[2].lower())]
    pick = exact if exact else found
    if len(pick) == 1:
        return pick[0][0], None
    if not pick:
        raise ctx.ToolError("no_match", q=args["query"].strip())
    n = ctx.cfg["asset_odds"]["max_choices"]
    return None, {
        "query": args["query"].strip(),
        "needs_choice": True,
        "note": ctx.teks.get("notes.asset_odds_choose", n=len(pick)),
        "candidates": [find_asset._candidate(r, ctx) for r in pick[:n]],
        "source_urls": [ctx.sumber.url(path)],
    }


def _life_row(aid, data, ctx):
    life = data["life"]
    path = life["index"].replace("{bucket}", str(aid // int(data["bucket"])))
    try:
        rows = ctx.sumber.json(path).get("rows", [])
    except ctx.SumberError as e:
        if e.kind != "not_found":
            raise
        rows = []
    return next((r for r in rows if r[0] == aid), None), ctx.sumber.url(path)


def _rank_now(row, ctx):
    """The asset's rank in the latest monthly ranking, from the search index row (0 = not ranked)."""
    try:
        found, _ = find_asset.search(row[1].lower(), ctx)
    except ctx.SumberError:
        return 0
    hit = next((r for r in found if r[0] == row[0]), None)
    return hit[6] if hit and isinstance(hit[6], int) else 0


def _ranking(s, life, rank_now, ctx):
    if s is None:
        return {"state": "never", "sentence": hayat.fill(life["text"]["asset_never"], first=life["start"])}
    shown = hayat.months_shown(s)
    first = hayat.fill(life["text"]["or_earlier"], month=s[1]) if s[5] else s[1]
    out = {
        "state": s[4],
        "first_ranked": s[1],
        "first_ranked_or_earlier": bool(s[5]),
        "last_ranked": s[2],
        "months_ranked": shown,
        "sentence": hayat.fill(life["text"]["asset_" + s[4]], first=first, last=s[2], months=shown,
                               missing=life.get("missing", "")),
    }
    out.update(hayat.history(s, ctx.cfg["asset_odds"]["history_points"]))
    if s[4] == "now" and rank_now:
        out["rank_now"] = rank_now
    if not out["recent"]:
        out["history_note"] = ctx.teks.get("notes.no_history")
    return out


def _cohort(s, life, ctx):
    """The life table of the year the asset was first ranked; none when it was ranked before the first snapshot."""
    if s is None:
        return None, "never"
    if s[5]:
        return None, "before_first_snapshot"
    year = s[1][:4]
    curve = life["years"].get(year)
    if not curve:
        return None, "no_cohort"
    c = ctx.cfg["asset_odds"]
    shown = hayat.months_shown(s)
    at = curve[shown] if shown < len(curve) else None
    window = c["exit_window_months"]
    out = {
        "year": year,
        "per": life["per"],
        "age_months": shown,
        "still_ranked_at_age": at,
        f"left_within_next_{window}m_pct": hayat.left_within(curve, shown, window) if at is not None else None,
        "table": hayat.cohort_table(curve, c["cohort_step_months"]),
    }
    if at is not None:
        out["sentence"] = hayat.fill(life["text"]["asset_cohort"], per=f"{life['per']:,}", year=year, n=at,
                                     months=shown)
    return out, None


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def _like_this(s, data, rank_now):
    """The site's 'coins like this' rate: assets at the same rank band and ranked age, % that left within a window."""
    like, b = data.get("like"), data.get("bands")
    if not like or not b:
        return None
    text = like["text"]
    if s is None:
        return {"rate": None, "reason": "never", "sentence": hayat.fill(text["none_never"], first=like["start"])}
    series = s[6] if len(s) > 6 and s[6] else []
    now = (series[-1] if series else 0) or rank_now
    if s[4] != "now" or not now:
        held = [r for r in series if r]
        return {"rate": None, "reason": "not_ranked_now",
                "sentence": hayat.fill(text["none_gone"], month=like["latest"], rank=f"#{held[-1]:,}" if held else "",
                                       last=s[2])}
    if s[5]:
        return {"rate": None, "reason": "before_first_snapshot",
                "sentence": hayat.fill(text["none_before"], first=like["start"])}
    age = s[3] - 1
    rb, ab = hayat.band(now, b["ranks"]), hayat.band(age, b["ages"])
    ranks = hayat.band_words(b["ranks"], rb, b["text"], "rank")
    ages = hayat.band_words(b["ages"], ab, b["text"], "age")
    cell = b["cells"].get(f"{rb},{ab}")
    if not cell:
        return {"rate": None, "reason": "too_few", "rank_band": ranks, "age_band": ages,
                "sentence": hayat.fill(text["none_few"], min=like["min"], ranks=ranks, ages=ages)}
    return {
        "rank_band": ranks,
        "age_band": ages,
        "window_months": b["window"],
        "left_within_window_pct": _num(cell[0]),
        "lower_95_pct": _num(cell[1]),
        "upper_95_pct": _num(cell[2]),
        "assets": int(_num(cell[3])),
        "sentence": hayat.fill(b["text"]["asset"], ranks=ranks, ages=ages, n=cell[3], q=cell[0] + "%",
                               window=b["window"], lo=cell[1], hi=cell[2], link="").strip(),
    }


def _groups(row, data, ctx):
    """Share of assets in each of this asset's groups (and overall) that are now inactive, with a 95% interval."""
    path = ctx.cfg["site"]["shares_csv"]
    rows = {(r["dimension"], r["group"]): r for r in ctx.sumber.csv(path)}
    keys = [("all", "all")] + [(d, row[6 + i]) for i, d in enumerate(data["dimensions"]) if len(row) > 6 + i and row[6 + i]]
    out = []
    for dim, grp in keys:
        r = rows.get((dim, grp))
        if r is None:
            continue
        share = _num(r["share_inactive"]) if r["share_inactive"] else None
        out.append({
            "dimension": dim,
            "group": grp,
            "n": int(r["n"]),
            "inactive": int(r["inactive"]),
            "share_inactive": share,
            "lower_95": _num(r["lower_95"]) if r["lower_95"] else None,
            "upper_95": _num(r["upper_95"]) if r["upper_95"] else None,
            "enough_data": share is not None,
        })
    return out, ctx.sumber.url(path)


def run(args, ctx):
    aid, choice = _resolve(args, ctx)
    if choice:
        return choice
    data = ctx.asset_data()
    row, id_path = find_asset.by_id(aid, ctx)
    if row is None:
        raise ctx.ToolError("unknown_id", id=aid, date=data.get("date"))
    s, life_url = _life_row(aid, data, ctx)
    rank_now = _rank_now(row, ctx) if s and s[4] == "now" else 0
    cohort, why = _cohort(s, data["life"], ctx)
    groups, shares_url = _groups(row, data, ctx)
    return {
        "id": aid,
        "symbol": row[1],
        "name": row[2],
        "status": row[3],
        "date_added": row[4] or None,
        "snapshot": data.get("date"),
        "url": ctx.public_url(aid),
        "ranking": _ranking(s, data["life"], rank_now, ctx),
        "cohort": cohort,
        "cohort_missing_reason": why,
        "like_this": _like_this(s, data, rank_now),
        "groups": groups,
        "note": ctx.teks.get("notes.asset_odds"),
        "source_urls": [ctx.sumber.url(id_path), life_url, shares_url],
    }
