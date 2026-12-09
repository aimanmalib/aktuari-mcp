# Changelog

## Unreleased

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
