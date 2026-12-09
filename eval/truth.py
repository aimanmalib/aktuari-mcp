"""Answer key for the eval, computed straight from Aktuari's published files.

This is a separate code path from `aktuari_mcp/tools` on purpose: it does not import the server. It reads the same
public files (the search index, the life index, the year life tables in the asset page's client-data, shares.csv) and
writes `eval/truth.json` with the snapshot it was computed on.

    python3 eval/truth.py            # fetch from the live site, write eval/truth.json
    python3 eval/truth.py --base file:///…/tests/fixtures/laman --out -   # another copy, print instead
"""

import argparse
import csv
import io
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent


class Site:
    """Fetches site files from an https:// or file:// base (no cache: the key is computed once per eval)."""

    def __init__(self, base, user_agent="aktuari-mcp-eval/0.1"):
        self.base = base.rstrip("/")
        self.ua = user_agent
        self.memo = {}

    def get(self, path):
        if path not in self.memo:
            if self.base.startswith("file://"):
                rel = urllib.parse.urlparse(path).path
                rel += "index.html" if rel.endswith("/") else ""
                f = pathlib.Path(urllib.parse.unquote(urllib.parse.urlparse(self.base).path + rel))
                self.memo[path] = f.read_bytes()
            else:
                req = urllib.request.Request(self.base + path, headers={"User-Agent": self.ua})
                with urllib.request.urlopen(req, timeout=30) as r:
                    self.memo[path] = r.read()
        return self.memo[path]

    def json(self, path):
        return json.loads(self.get(path))

    def script_json(self, page, cls):
        html = self.get(page).decode("utf-8", "replace")
        m = re.search(r'<script[^>]*class="%s"[^>]*>(.*?)</script>' % re.escape(cls), html, re.S)
        return json.loads(m.group(1))


def letter_rows(site, symbol):
    """Rows of the search index file that holds `symbol` ([id, symbol, name, status, added, chain, rank_now, …])."""
    pattern = site.script_json("/cari/", "search-data")["index"]
    c = symbol[:1].lower()
    key = c if re.fullmatch(r"[a-z0-9]", c) else "other"
    return site.json(pattern.replace("{key}", key))["rows"]


def life_row(site, asset_id):
    life = site.script_json("/aset/", "client-data")["life"]
    bucket = site.script_json("/aset/", "client-data")["bucket"]
    rows = site.json(life["index"].replace("{bucket}", str(int(asset_id) // bucket)))["rows"]
    return next(r for r in rows if r[0] == int(asset_id))


def same_symbol(site, symbol):
    return [r for r in letter_rows(site, symbol) if str(r[1]).upper() == symbol.upper()]


def k_best_ranked_id(site, symbol):
    ranked = [r for r in same_symbol(site, symbol) if r[6]]
    return min(ranked, key=lambda r: r[6])[0]


def k_same_symbol_count(site, symbol):
    return len(same_symbol(site, symbol))


def k_months_ranked(site, asset_id):
    """Months between first and last ranked month; an asset still ranked counts up to now (not both ends)."""
    row = life_row(site, asset_id)
    (y0, m0), (y1, m1) = (map(int, row[1].split("-")), map(int, row[2].split("-")))
    gap = (y1 - y0) * 12 + (m1 - m0)
    return gap if row[4] == "now" else gap + 1


def k_still_ranked(site, year, months):
    return site.script_json("/aset/", "client-data")["life"]["years"][str(year)][int(months)]


def k_inactive_share_pct(site, dimension, group):
    path = "/data/shares.csv"
    for r in csv.DictReader(io.StringIO(site.get(path).decode("utf-8"))):
        if r["dimension"] == dimension and r["group"] == group:
            return round(float(r["share_inactive"]) * 100, 2)
    raise KeyError(f"{dimension}/{group}")


KINDS = {
    "best_ranked_id": k_best_ranked_id,
    "same_symbol_count": k_same_symbol_count,
    "months_ranked": k_months_ranked,
    "still_ranked_per_1000": k_still_ranked,
    "inactive_share_pct": k_inactive_share_pct,
}


def compute(site, questions):
    snapshot = site.json("/data/summary.json")["snapshot"]
    answers = {q["id"]: KINDS[q["truth"]["kind"]](site, *q["truth"]["args"]) for q in questions}
    return {"snapshot": snapshot, "base": site.base, "answers": answers}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://aktuari.sasateguh.com")
    ap.add_argument("--questions", default=str(HERE / "questions.json"))
    ap.add_argument("--out", default=str(HERE / "truth.json"))
    a = ap.parse_args(argv)
    questions = json.loads(pathlib.Path(a.questions).read_text())["questions"]
    data = json.dumps(compute(Site(a.base), questions), indent=1) + "\n"
    if a.out == "-":
        sys.stdout.write(data)
    else:
        pathlib.Path(a.out).write_text(data)
        print(f"wrote {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
