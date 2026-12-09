# Changelog

## 0.1.2 — 2026-12-09

- README (English and Bahasa Melayu): the demo video link points to the narrated 92 s video
  (https://youtu.be/C0UmMauXmh4); the first 81 s cut stays linked in the required-items table.
- Demo video v2 (92 s, with narration): `demo/narration.json` holds the twelve narration lines; `demo/video.py stage DIR
  --voice VOICE_DIR` places each recorded line at its scene, mixes and normalises the sound to −16 LUFS, and times the
  subtitles to the voice; `publish` records length, sha256, loudness and the YouTube text. Terminal text is 28 px.
- New `agent` scene (`demo/show.py agent`): replays two recorded runs from `eval/runs` on the same question, without the
  server (answer 8) and with it (`find_asset`, answer 63). The run files are named in `demo/video.json`; nothing is re-run.

## 0.1.1 — 2026-12-09

- README (English and Bahasa Melayu): "Where the API got in the way" notes, a table of the hackathon's required items with
  links (repo, demo video, post on X, DoraHacks entry, live site, evidence, note on the API), a `live_check` example in Python with the recorded
  receipt, and a CI badge. A test runs that example against a local stand-in for CoinMarketCap and checks the receipt shown.
- CI: GitHub Actions runs the offline unit tests on Python 3.10 and 3.12 for every push and pull request, without secrets.
- Package metadata: `readme`, keywords and project links (homepage, repository, changelog) in `pyproject.toml`.
- Demo video build: `demo/show.py` gains `live` and `eval` scenes, real runs recorded in `demo/scenes/*.cast`, and
  `demo/video.py` turns them into an 81 s 1920×1080 video with burned-in subtitles (text and timing in `demo/video.json`).

## 0.1.0 — 2026-12-09

- MCP server over stdio, Python standard library only (`python3 -m aktuari_mcp`), protocol versions 2024-11-05 to 2025-11-25.
- Tools: `find_asset`, `asset_odds`, `cohort_table`, `live_check` over the public derived files of
  https://aktuari.sasateguh.com and CoinMarketCap `/v2/cryptocurrency/info`.
- Settings in `aktuari_mcp/config.json`; tool text in English and Bahasa Melayu (`AKTUARI_MCP_LANG`).
- File cache with a time limit and a download size cap; live calls capped per server process.
- Eval with and without the server: `eval/`, results in `docs/EVAL.md` and `eval/summary.json`.
- Example client `examples/ask.py` and client config `examples/mcp.json`.
