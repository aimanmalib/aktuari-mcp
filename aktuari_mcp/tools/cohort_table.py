"""cohort_table: how groups of crypto assets have fared in CoinMarketCap's ranking, from the site's published numbers.

Two sources, both published by the site:
- dimension "year" (config cohort_table.year_dimension): the life table of each year's cohort in the asset page's
  "client-data" (`life.years`: per 1,000 assets first ranked that year, how many were still ranked after each month);
- every dimension in /data/shares.csv (all, quarter, tag, chain): the share of the group's assets now inactive, 95% interval.
"""

from .. import hayat

NAME = "cohort_table"


def schema(ctx):
    t = ctx.teks
    return {
        "name": NAME,
        "title": t.get("tools.cohort_table.title"),
        "description": t.get("tools.cohort_table.description"),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dimension": {"type": "string", "description": t.get("tools.cohort_table.dimension"), "minLength": 1,
                              "maxLength": ctx.cfg["cohort_table"]["max_arg_length"]},
                "group": {"type": "string", "description": t.get("tools.cohort_table.group"), "minLength": 1,
                          "maxLength": ctx.cfg["cohort_table"]["max_arg_length"]},
            },
            "required": ["dimension"],
            "additionalProperties": False,
        },
    }


def _text_arg(args, key, ctx):
    v = args.get(key)
    if v is None:
        return None
    if not isinstance(v, str) or not v.strip():
        raise ctx.ToolError("bad_" + key)
    v = v.strip().lower()
    if len(v) > ctx.cfg["cohort_table"]["max_arg_length"]:
        raise ctx.ToolError("bad_" + key)
    return v


def _year_row(year, curve, life, milestones):
    """One year's cohort: still ranked per `per` at each milestone age (None when the cohort is not that old yet)."""
    return {
        "group": year,
        "per": life["per"],
        "months_observed": len(curve) - 1,
        "still_ranked": {str(m): (curve[m] if m < len(curve) else None) for m in milestones},
    }


def _years(group, data, ctx):
    life, c = data["life"], ctx.cfg["cohort_table"]
    years = life["years"]
    url = ctx.sumber.url(ctx.cfg["site"]["asset_page"])
    if group is not None and group not in years:
        raise ctx.ToolError("unknown_group", group=group, dimension=c["year_dimension"], valid=", ".join(sorted(years)))
    pick = [group] if group else sorted(years)
    out = {
        "dimension": c["year_dimension"],
        "kind": "life_table",
        "per": life["per"],
        "first_month": life["start"],
        "milestone_months": c["milestone_months"],
        "rows": [_year_row(y, years[y], life, c["milestone_months"]) for y in pick],
        "note": ctx.teks.get("notes.cohort_years"),
    }
    if group:
        step = ctx.cfg["asset_odds"]["cohort_step_months"]
        out["table"] = hayat.cohort_table(years[group], step)
    return out, url


def _shares(dim, group, csv_rows, ctx):
    rows = [r for r in csv_rows if r["dimension"] == dim]
    if group is not None:
        groups = sorted(r["group"] for r in rows)
        rows = [r for r in rows if r["group"].lower() == group]
        if not rows:
            raise ctx.ToolError("unknown_group", group=group, dimension=dim, valid=", ".join(groups))
    parsed = [hayat.share_row(r) for r in rows]
    if dim != "quarter":  # quarters read best in time order; tags and chains by size
        parsed.sort(key=lambda r: (-r["n"], r["group"]))
    return {
        "dimension": dim,
        "kind": "inactive_share",
        "rows": parsed,
        "note": ctx.teks.get("notes.cohort_shares"),
    }


def run(args, ctx):
    dim = _text_arg(args, "dimension", ctx)
    if dim is None:
        raise ctx.ToolError("bad_dimension")
    group = _text_arg(args, "group", ctx)
    data = ctx.asset_data()
    path = ctx.cfg["site"]["shares_csv"]
    year_dim = ctx.cfg["cohort_table"]["year_dimension"]
    csv_rows = ctx.sumber.csv(path)
    valid = [year_dim] + list(dict.fromkeys(r["dimension"] for r in csv_rows))
    if dim not in valid:
        raise ctx.ToolError("unknown_dimension", dimension=dim, valid=", ".join(valid))
    if dim == year_dim:
        out, url = _years(group, data, ctx)
    else:
        out, url = _shares(dim, group, csv_rows, ctx), ctx.sumber.url(path)
    out["snapshot"] = data.get("date")
    out["dimensions"] = valid
    out["source_urls"] = [url]
    return out
