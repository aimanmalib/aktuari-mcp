# Eval: the same questions with and without Aktuari MCP

Can an agent answer numeric questions about CoinMarketCap's ranking history — which of 63 `TRUMP` tokens (any letter
case) is the ranked one, how long an asset stayed ranked, how many of every 1,000 assets from a year survive — with
this server, and without it? This page counts it. Every run, including any that failed, is a JSON file in [`eval/runs/`](../eval/runs/);
the totals are in [`eval/summary.json`](../eval/summary.json).

## Result

<!-- summary:start -->
- Runs: 40 (20 with the tool, 20 without it), models `claude-haiku-5-5`, `claude-sonnet-5-5`; failed to finish: 0 with, 0 without.
- Correct answers: **20 of 20 with the tool**, **3 of 20 without it**.
- Tool called before the answer: 20 of 20 runs with the tool.
- Answer key snapshot: 2026-12-08 19:00 UTC. Claude Code 2.1.340; `apiKeySource` in every run: `none`.

| Model | With the tool: correct | Without it: correct |
|---|---|---|
| `claude-haiku-5-5` | 10 of 10 | 1 of 10 |
| `claude-sonnet-5-5` | 10 of 10 | 2 of 10 |

| Question | Answer key | With the tool: correct | Without it: correct |
|---|---|---|---|
| q01 | 35336 | 2 of 2 | 2 of 2 |
| q02 | 63 | 2 of 2 | 0 of 2 |
| q03 | 32724 | 2 of 2 | 0 of 2 |
| q04 | 33 | 2 of 2 | 0 of 2 |
| q05 | 43 | 2 of 2 | 1 of 2 |
| q06 | 146 | 2 of 2 | 0 of 2 |
| q07 | 387 | 2 of 2 | 0 of 2 |
| q08 | 368 | 2 of 2 | 0 of 2 |
| q09 | 10.61 | 2 of 2 | 0 of 2 |
| q10 | 3.4 | 2 of 2 | 0 of 2 |
<!-- summary:end -->

What the runs show (read from the run files on 9 December 2026):

- Without the tool, both models knew the official `TRUMP` id (q01), a well-known token. They missed every question
  that needs the ranking history: symbol counts (guesses of 8, 15 and 70 against 63 and 33), survival per 1,000,
  inactive shares (guesses of 28 % and 40 % against 10.61 % and 3.4 %). One control answer to q05 (44 against 43) falls
  inside the one-month tolerance; two control replies (q02 and q03, Sonnet) gave no `ANSWER:` line — the q02 one wrote
  out tool calls as plain text, though that arm has no tools.
- With the tool, every run called it before answering, and the 20 answers match the key. No run needed `live_check`.

## Method

- **Questions.** Ten numeric questions in [`eval/questions.json`](../eval/questions.json): two ambiguous symbols (which
  id is the ranked one), two symbol counts, two ranking ages (one asset still ranked, one gone), two survival rates
  from the year life tables, two inactive shares (a chain and a tag). Each reply must end with `ANSWER: <number>`.
- **Answer key.** [`eval/truth.py`](../eval/truth.py) computes every answer straight from the site's published files
  (search index, life index, the year tables in the asset page's `client-data`, `shares.csv`). It does not import the
  server: a separate code path, so a bug in a tool does not also make the key agree with it. The snapshot it read is
  in [`eval/truth.json`](../eval/truth.json).
- **Agent.** Claude Code in print mode (`claude -p`), signed in with a subscription account; the script removes
  `ANTHROPIC_API_KEY`, and each run file records the `apiKeySource` Claude Code reported. Two models, named in
  [`eval/eval.config.json`](../eval/eval.config.json). Each run starts in a new empty temp folder; user settings and
  home instruction files are not loaded; built-in tools are off (`--tools ''`, so no web search or shell).
- **With the tool.** The only MCP server is `python3 -m aktuari_mcp` from this repository, and its four tools are the
  only tools allowed. `CMC_API_KEY` is removed from the environment, so `live_check` refuses without a call: eval runs
  spend no CMC credits. **Control.** The same prompt with no MCP server and no tools.
- **Scoring** ([`eval/score.py`](../eval/score.py), unit tested). The number on the last `ANSWER:` line against the key:
  ids and counts exact; months and per-1,000 values within 1; percentages within 1 % of the value or 0.1 points. A
  missing `ANSWER:` line counts as wrong.

Rerun with `python3 eval/truth.py && python3 eval/run.py` (a signed-in Claude Code; four runs at a time).
`python3 eval/run.py --report` rebuilds the summary and the tables from the run files.

## Limits

- One run per model, question and arm: the counts show behaviour on this setup, not a rate to rely on.
- The key and the tool read the same published files; the eval measures whether an agent can get the site's numbers
  through the tools, not whether the site's method is right (that method is on the site's own pages).
- The control has no tools at all, not even web search; an agent with web access could read the site's pages directly.

## Runs

<!-- runs:start -->
| Run | Model | Arm | Tools used | Answer | Key | Correct | Run |
|---|---|---|---|---|---|---|---|
| q01-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | find_asset | 35336 | 35336 | yes | ok |
| q01-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 35336 | 35336 | yes | ok |
| q01-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | find_asset | 35336 | 35336 | yes | ok |
| q01-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 35336 | 35336 | yes | ok |
| q02-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | find_asset | 63 | 63 | yes | ok |
| q02-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 8 | 63 | no | ok |
| q02-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | find_asset | 63 | 63 | yes | ok |
| q02-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | - | 63 | no | ok |
| q03-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | find_asset | 32724 | 32724 | yes | ok |
| q03-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 28500 | 32724 | no | ok |
| q03-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | find_asset | 32724 | 32724 | yes | ok |
| q03-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | - | 32724 | no | ok |
| q04-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | find_asset | 33 | 33 | yes | ok |
| q04-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 15 | 33 | no | ok |
| q04-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | find_asset | 33 | 33 | yes | ok |
| q04-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 70 | 33 | no | ok |
| q05-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | asset_odds | 43 | 43 | yes | ok |
| q05-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 35 | 43 | no | ok |
| q05-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | asset_odds | 43 | 43 | yes | ok |
| q05-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 44 | 43 | yes | ok |
| q06-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | asset_odds | 146 | 146 | yes | ok |
| q06-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 24 | 146 | no | ok |
| q06-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | asset_odds | 146 | 146 | yes | ok |
| q06-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 50 | 146 | no | ok |
| q07-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | cohort_table | 387 | 387 | yes | ok |
| q07-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 300 | 387 | no | ok |
| q07-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | cohort_table | 387 | 387 | yes | ok |
| q07-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 400 | 387 | no | ok |
| q08-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | cohort_table | 368 | 368 | yes | ok |
| q08-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 150 | 368 | no | ok |
| q08-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | cohort_table | 368 | 368 | yes | ok |
| q08-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 250 | 368 | no | ok |
| q09-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | cohort_table | 10.61 | 10.61 | yes | ok |
| q09-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 28 | 10.61 | no | ok |
| q09-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | cohort_table | 10.6 | 10.61 | yes | ok |
| q09-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 45 | 10.61 | no | ok |
| q10-haiku-5-5-with-tool-1 | `claude-haiku-5-5` | with tool | cohort_table | 3.4 | 3.4 | yes | ok |
| q10-haiku-5-5-without-tool-1 | `claude-haiku-5-5` | without tool | - | 25 | 3.4 | no | ok |
| q10-sonnet-5-5-with-tool-1 | `claude-sonnet-5-5` | with tool | cohort_table | 3.4 | 3.4 | yes | ok |
| q10-sonnet-5-5-without-tool-1 | `claude-sonnet-5-5` | without tool | - | 40 | 3.4 | no | ok |
<!-- runs:end -->
