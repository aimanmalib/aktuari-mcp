# 0002 — asset_odds and live_check: what they read and why

Date: 2026-12-09 · Status: accepted

## asset_odds
- Reads only the site's published files: the id index and life index named in `/aset/` `client-data`, and
  `/data/shares.csv` (path in `config.json` `site.shares_csv`; the site names it on no page). Arithmetic mirrors
  the site's `/static/asset-client.js` (`lifeLine`, `likeCard`) so the tool and the asset page agree.
- Months ranked = life row count − 1 when the asset is ranked now (the site's "shown" months).
- The life index carries a monthly rank series only for assets that left the ranking. For ranked assets the
  current rank comes from the search (letter) index row; best rank and the chart stay on the asset page (`url`).
  The answer says so in `history_note` rather than parsing the page's SVG.
- Cohort table: every `asset_odds.cohort_step_months` months, still ranked per 1,000 and
  q = 1 − l(x+12)/l(x). Assets ranked in the first snapshot have no cohort (age unknown).
- A query naming several assets returns `needs_choice` (not an error) so an agent picks an id.

## live_check
- One `GET /v2/cryptocurrency/info?id=` per call, key from the env variable `cmc.key_env`, sent only as the
  `cmc.key_header` header. Receipt names `$CMC_API_KEY` in its curl line; CMC error text is scrubbed of the key.
- `cmc.max_live_calls` per server process; no key = tool error with no request.
- Non-200 = tool error that still carries the receipt (status, credit_count).
- Undo: drop the module from `tools/__init__.py MODULES`.
