# Security

- **API key.** `live_check` reads the CoinMarketCap key from the environment variable named in `aktuari_mcp/config.json`
  (`CMC_API_KEY`) and sends it only as the `X-CMC_PRO_API_KEY` request header to the CoinMarketCap base URL in the same file.
  The key is not returned in tool results, not logged, and not written to the cache. Error text from CoinMarketCap is masked
  if it ever contains the key. Receipts show `$CMC_API_KEY`, the variable name.
- **Spending.** Each `live_check` is one request (CoinMarketCap reports the credits in `credit_count`). A server process makes
  at most `cmc.max_live_calls` live calls (5 by default). Without a key, no request is made.
- **Network.** Other tools only read the public site in `site.base` (or `AKTUARI_MCP_BASE`), with a timeout and a download size
  cap (`http.max_bytes`). Nothing is uploaded.
- **Output.** stdout carries JSON-RPC messages only; logs go to stderr.

Found a problem? Open a private security advisory on the GitHub repository rather than a public issue.
