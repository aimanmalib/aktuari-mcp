# aktuari-mcp

MCP server (stdio, Python standard library) for Aktuari's published CoinMarketCap life tables. Work in progress.

```sh
python3 -m aktuari_mcp          # speaks MCP on stdin/stdout; logs to stderr
python3 -m unittest discover -s tests -t .
```

Tools so far: `find_asset`. Settings: `aktuari_mcp/config.json`; text: `aktuari_mcp/locales/`.
