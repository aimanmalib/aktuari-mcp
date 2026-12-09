# 0001 — Standard library only, stdio transport, site data read from the site's own pages

Date: 2026-12-09 · Status: accepted

## Decision

- The server is plain Python (>= 3.10) with **no dependencies** (`pyproject.toml dependencies = []`): `json`, `urllib`,
  `hashlib`, `pathlib`. Tests use `unittest` and `http.server`.
- Transport is **MCP over stdio**: one JSON-RPC 2.0 message per line. stdout carries JSON-RPC only; every log line goes
  to stderr. Methods: `initialize` (echoes a known `protocolVersion`, else the newest in `config.json`), `ping`,
  `tools/list`, `tools/call`; notifications get no reply. A tool failure is a tool result with `isError: true` and a
  message from `locales/<lang>.json`, never a traceback on stdout.
- Data comes from the public site <https://aktuari.sasateguh.com>. The server does not hard-code index paths or
  bucket sizes: it reads the JSON the site gives its own scripts (`<script class="search-data">` on `/cari/`,
  `<script class="client-data">` on `/aset/`), so a site rebuild that changes `?v=` or the bucket size keeps working.
  `config.json` holds only the base URL and those two page paths.
- Downloads are capped (`http.max_bytes`) and cached as files under `~/.cache/aktuari-mcp` for `cache.ttl_seconds`.
  `AKTUARI_MCP_BASE` may be a `file://` URL to a recorded copy; the tests use `tests/fixtures/laman`, trimmed to a few
  dozen rows per file.

## Why

A judge or user can run it with any Python 3 and nothing to install, which is the shortest path from README to a
working tool. The official SDK would add a dependency tree for five methods.

## Way back

Swap `stdio.py` for the official `mcp` SDK's server class and register the same `tools/*.run` functions; the tools do
not depend on the transport. The site client (`sumber.py`) is the only module that knows URLs.
