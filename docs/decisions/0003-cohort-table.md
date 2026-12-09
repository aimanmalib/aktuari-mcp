# 0003 — `cohort_table` reads two published sources, and nothing else

Date: 2026-12-09 · Status: accepted

## Context
The fourth tool answers group questions ("of every 1,000 assets first ranked in 2021, how many were still ranked
after 24 months?", "what share of ethereum-chain assets is now inactive?"). The site publishes two group sources:
`life.years` in the asset page's `client-data` (a life table per year of first ranking, per 1,000, monthly ages) and
`/data/shares.csv` (`dimension,group,n,inactive,share_inactive,lower_95,upper_95` for all / quarter / tag / chain).

## Decision
- `dimension = "year"` (name in `config.json cohort_table.year_dimension`) reads `life.years`; every other dimension is
  whatever `shares.csv` publishes. The list of valid dimensions is built from the data at call time, so a new
  dimension on the site appears without a code change; an unknown dimension or group returns the valid list.
- Year rows give `still_ranked` at the milestone ages in `config.json cohort_table.milestone_months` (null when the
  cohort is not that old). With one `group` year the full 12-month table (`hayat.cohort_table`, the same arithmetic as
  `asset_odds`) is added.
- The values are the site's own (the site's `/static/asset-client.js` reads `life.years[year][age]` the same way); the
  tool does not re-estimate. Young cohorts' oldest ages rest on few assets — the note says so.
- Parsing one `shares.csv` row moved to `hayat.share_row`, shared by `asset_odds` and `cohort_table`.
- `n` per year cohort is not published by the site, so year rows carry no `n` (not derived from the life index:
  that would mean downloading every bucket).

## Way back
Remove `cohort_table` from `tools/__init__.py MODULES`; the other three tools do not depend on it.
