<p align="center"><img src="docs/images/logo.svg" width="112" height="112" alt="Aktuari MCP"></p>

<h1 align="center">Aktuari MCP</h1>

<p align="center"><img src="https://img.shields.io/badge/licence-MIT-12261F" alt="Licence: MIT"> <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-12261F" alt="Python 3.10+, standard library only"> <img src="https://img.shields.io/badge/MCP-stdio-E8A23A" alt="MCP over stdio"></p>

<p align="center"><b>Give an agent CoinMarketCap's ranking history as numbers.</b> · <i>Sejarah ranking CoinMarketCap untuk ejen, dalam angka.</i><br>
<a href="#try-it-in-60-seconds">Try it</a> · <a href="docs/EVAL.md">Eval</a> · <a href="https://aktuari.sasateguh.com">Live site</a> · <a href="README.ms.md">Bahasa Melayu</a><br>
Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

With the server, agents answered 20 of 20 numeric questions right; without it, 3 of 20.

<p align="center"><img src="docs/images/symbols-odds.gif" width="49%" alt="find_asset and asset_odds on the live site"> <img src="docs/images/cohorts.gif" width="49%" alt="cohort_table: per 1,000 assets of each entry year still ranked after 12, 24, 36, 60 months"></p>

**An MCP server that gives an agent CoinMarketCap's ranking history as numbers: how long assets like this one usually stay
ranked, which of 63 `TRUMP` tokens is the real one, and a live CoinMarketCap check with a receipt.**

Plain Python 3.10+, standard library only, no install step. It speaks MCP over stdio and reads the public, derived files of
[Aktuari](https://aktuari.sasateguh.com) (life tables built from every monthly CoinMarketCap `listings/historical` ranking since
May 2013), plus one live call to CoinMarketCap's `/v2/cryptocurrency/info`.

An entry to **Build with CMC: API Hackathon Round 2** (#BuildwithCMC).

## Results: the same 10 questions, with and without the server

From [`eval/summary.json`](eval/summary.json) (answer key snapshot 2026-12-08 19:00 UTC, models `claude-haiku-5-5` and
`claude-sonnet-5-5`, 40 runs, 0 failed to finish):

| | Correct answers |
|---|---|
| Agent **with** Aktuari MCP | **20 of 20** |
| Same agent, **without** it (no tools) | **3 of 20** |

Without the server the agent knew the official `TRUMP` id, a famous token, and missed nearly every question that needs the
ranking history: symbol counts (guessed 8 against 63), survival per 1,000 assets, inactive shares (guessed 28 % against 10.61 %).
With it, every run called a tool before answering. Questions, method, per-question table and limits: [docs/EVAL.md](docs/EVAL.md).
Every run, including the control, is a file in [`eval/runs/`](eval/runs/).

## Try it in 60 seconds

```sh
git clone https://github.com/aimanmalib/aktuari-mcp
cd aktuari-mcp
python3 -m unittest discover -s tests -t .     # offline, uses recorded fixtures
python3 examples/ask.py find_asset '{"query": "TRUMP", "limit": 3}'
```

`examples/ask.py` is a small MCP client: it starts the server, does the `initialize` handshake and prints one tool result.

**From a terminal** with the `claude` command line, in the cloned folder:

```sh
claude mcp add aktuari -e PYTHONPATH="$PWD" -e CMC_API_KEY="$CMC_API_KEY" -- python3 -m aktuari_mcp
```

**Desktop apps, editors and other MCP clients:** copy [`examples/mcp.json`](examples/mcp.json) into the client's MCP settings
and replace `/path/to/aktuari-mcp` with the cloned folder. Fill in `CMC_API_KEY` only for `live_check`; the other three tools
work without any key, and with it empty `live_check` refuses without calling CoinMarketCap.

Then ask, for example: *"Of the assets that entered CoinMarketCap's ranking in 2021, how many per 1,000 were still ranked two years
later?"* or *"Which PEPE is the real one, and how long has it been ranked?"*

## Tools

| Tool | Input | What it returns |
|---|---|---|
| `find_asset` | `query` (symbol, name or id), `limit` | Candidates ordered exact match → ranked now (best rank first) → status (active, inactive, untracked); how many assets share the symbol in any letter case and an `ambiguous` flag. |
| `asset_odds` | `id`, or a `query` naming one asset | Months in the monthly ranking, now or gone, rank history for assets that left, the life table of its entry year (per 1,000), the exit rate of assets with a similar rank and age with a 95 % interval, inactive shares of its chain and tag. |
| `cohort_table` | `dimension` (`year`, `quarter`, `chain`, `tag`), optional `group` | Per 1,000 assets of each entry year still ranked after 12, 24, 36 and 60 months; or inactive share with a 95 % interval for each quarter, chain or tag. |
| `live_check` | `id` | One live `GET /v2/cryptocurrency/info?id=…` call; CoinMarketCap's symbol, name and date added side by side with Aktuari's record, and a receipt. |

Every result is JSON in `structuredContent` (and as text), with `snapshot` and `source_urls`, so an agent can quote where a number
came from. Wrong input or an unreachable site returns `isError: true` with a plain message; stdout carries JSON-RPC only.

Example (live site, 9 December 2026): `find_asset {"query": "TRUMP"}` → 63 assets share the symbol; the first candidate is id
35336 (`OFFICIAL TRUMP`), rank 105 now. `asset_odds {"id": 24478}` → Pepe, first ranked 2023-05, ranked now for 43 months; of every
1,000 assets that entered in 2023, 127 were still ranked at 43 months.

## CoinMarketCap endpoints used

| Who calls it | Endpoint | For |
|---|---|---|
| This server (`live_check`), with your key | `GET /v2/cryptocurrency/info?id=<id>` | A live check of one asset, with `status.credit_count` in the receipt |
| The Aktuari site, when it builds its files | `GET /v1/cryptocurrency/listings/historical` | Every ranked id on the first of each month, May 2013 → December 2026: the life tables and ranking ages |
| The Aktuari site | `GET /v1/cryptocurrency/map` (`active`, `inactive`, `untracked`) | The catalogue of every listed asset and its status: the symbol index and inactive shares |
| The Aktuari site | `GET /v2/cryptocurrency/info` (batches of 100) | Tags, platform and date added |

This server never downloads raw CoinMarketCap data in bulk: it reads only the site's published, derived files it needs (one
index letter, one life-index bucket, `shares.csv`), caches them under `~/.cache/aktuari-mcp` for 6 hours, and caps each download.

## What the CMC API made possible

- **Survival odds, not prices.** Monthly `listings/historical` going back to 2013 is what lets the site count, for every entry
  year, how many assets were still ranked a year, two years, five years later. No price feed answers "how long do assets like
  this last?".
- **Telling look-alikes apart.** `map` with `listing_status=inactive` and `untracked` holds the dead and unranked tokens that a
  live listing hides; that is how `find_asset` knows 63 assets carry `TRUMP`.
- **A checkable answer.** `live_check` asks `/v2/cryptocurrency/info` right now and shows the credit it cost. Recorded receipt
  ([docs/receipts/live-check-2026-12-09.json](docs/receipts/live-check-2026-12-09.json)): id 1, HTTP 200, `credit_count` 1,
  572 ms; symbol, name and date added match Aktuari's record.

## Tests

`python3 -m unittest discover -s tests -t .` runs offline in a few seconds on recorded copies of the site's files
(`tests/fixtures/`, under 300 KB): a real stdio session through a subprocess (`initialize` → `tools/list` → `tools/call`),
each tool's numbers against hand-computed values, `live_check` against a local HTTP server (the key is sent as a header and
never appears in the result), the eval scorer, and the examples in this README.

## Limits

- Numbers are as of the snapshot of the site's files (shown in every result); the site rebuilds them, this server does not.
- Month-by-month rank history is published only for assets that have left the ranking; for ranked assets the server gives
  the current rank and the months ranked.
- `untracked` assets were never in the ranking, so they have no ranking age or life table.
- `live_check` makes at most 5 calls per server process (`cmc.max_live_calls`) and needs your own CoinMarketCap key.
- The eval is 10 questions, 2 models, one run each per arm: it shows what the server adds on these questions, not a general
  accuracy figure.

## Settings

All values live in [`aktuari_mcp/config.json`](aktuari_mcp/config.json): site URL, cache time, download cap, CoinMarketCap base URL
and endpoint, key variable name, live calls allowed per server process (5), result limits. Environment overrides:
`AKTUARI_MCP_BASE` (another site copy, or a `file://` folder), `AKTUARI_MCP_CACHE`, `AKTUARI_MCP_CMC_BASE`, and `AKTUARI_MCP_LANG`
(`en` or `ms`: tool descriptions and error messages come from [`aktuari_mcp/locales/`](aktuari_mcp/locales/)).

## Your API key

`live_check` reads `CMC_API_KEY` from the server's environment and sends it only as the `X-CMC_PRO_API_KEY` header to
CoinMarketCap. The key is never returned, logged or written: the receipt names the variable (`$CMC_API_KEY`), not its value.
Without a key, `live_check` refuses before making any call. More in [SECURITY.md](SECURITY.md).

## Data and licence

Code: MIT ([LICENSE](LICENSE)). Data: CoinMarketCap API, as derived and published by Aktuari; numbers carry the snapshot date of
the files they came from. This is ranking history, not investment advice.

Design notes: [docs/decisions/](docs/decisions/). Changes: [CHANGELOG.md](CHANGELOG.md).

## Work with Sasa Teguh

I built this project. I run [Sasa Teguh](https://sasateguh.com), a studio in Malaysia that builds websites found on Google and in AI answers, and sets up systems like this one for businesses.

[Book a call](https://sasateguh.com/book) · hello@sasateguh.com · [More from Sasa Teguh](https://github.com/sasateguh)
