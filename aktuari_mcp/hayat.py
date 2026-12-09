"""Pure arithmetic over the site's published life data (no I/O), the same rules as the site's /static/asset-client.js.

Life row (ADR 0031 of the site): [id, first ranked "YYYY-MM", last ranked "YYYY-MM", months counted with both ends,
"now" | "recent" | "gone", 1 if already ranked in the first snapshot, [monthly ranks from the first month, 0 = missing]].
"""


def add_months(month, n):
    y, m = int(month[:4]), int(month[5:7])
    t = y * 12 + (m - 1) + n
    return f"{t // 12:04d}-{t % 12 + 1:02d}"


def months_shown(row):
    """An asset ranked now shows the months since its first ranking (one fewer than the count with both ends)."""
    return row[3] - 1 if row[4] == "now" else row[3]


def history(row, points):
    """The last `points` monthly ranks (None where missing), the best rank and its month, the latest rank held."""
    series = row[6] if len(row) > 6 and row[6] else []
    marks = [{"month": add_months(row[1], i), "rank": r or None} for i, r in enumerate(series)]
    held = [m for m in marks if m["rank"]]
    best = min(held, key=lambda m: (m["rank"], m["month"])) if held else None
    now = series[-1] if series and row[4] == "now" else 0
    return {
        "rank_now": now or None,
        "best_rank": best["rank"] if best else None,
        "best_rank_month": best["month"] if best else None,
        "last_rank": held[-1]["rank"] if held else None,
        "last_rank_month": held[-1]["month"] if held else None,
        "recent": marks[-points:],
    }


def cohort_table(curve, step):
    """Rows every `step` months: still ranked per `per` and the share that left within the next `step` months."""
    rows = []
    for age in range(0, len(curve), step):
        nxt = curve[age + step] if age + step < len(curve) else None
        left = round(100 * (1 - nxt / curve[age]), 1) if nxt is not None and curve[age] else None
        rows.append({"age_months": age, "still_ranked": curve[age], f"left_within_next_{step}m_pct": left})
    return rows


def left_within(curve, age, window):
    """Of the cohort still ranked at `age` months, the % that left within the next `window` months (None if unknown)."""
    if age + window >= len(curve) or not curve[age]:
        return None
    return round(100 * (1 - curve[age + window] / curve[age]), 1)


def band(value, bounds):
    found = 0
    for i, low in enumerate(bounds):
        if value >= low:
            found = i
    return found


def band_words(bounds, i, text, kind):
    lo = f"{bounds[i]:,}"
    if i + 1 < len(bounds):
        return text[f"{kind}_range"].replace("{lo}", lo).replace("{hi}", f"{bounds[i + 1] - 1:,}")
    return text[f"{kind}_open"].replace("{lo}", lo)


def fill(template, **values):
    """The site's own {name} templates (not Python format strings: they may hold other braces)."""
    for k, v in values.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def share_row(r):
    """One row of the site's /data/shares.csv: the share of a group's assets that are now inactive, with a 95% interval
    (empty share = too few assets for the site to publish a rate)."""
    share = _num(r["share_inactive"]) if r["share_inactive"] else None
    return {
        "dimension": r["dimension"],
        "group": r["group"],
        "n": int(r["n"]),
        "inactive": int(r["inactive"]),
        "share_inactive": share,
        "lower_95": _num(r["lower_95"]) if r["lower_95"] else None,
        "upper_95": _num(r["upper_95"]) if r["upper_95"] else None,
        "enough_data": share is not None,
    }
