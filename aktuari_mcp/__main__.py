"""Entry point: `python3 -m aktuari_mcp` runs the stdio MCP server."""

import sys

from .stdio import main

if __name__ == "__main__":
    sys.exit(main())
