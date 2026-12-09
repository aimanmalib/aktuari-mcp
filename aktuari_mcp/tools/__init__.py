"""Tool registry. One module per tool; each exposes NAME, schema(ctx) and run(args, ctx)."""

import json

from . import asset_odds, cohort_table, find_asset, live_check

MODULES = [find_asset, asset_odds, cohort_table, live_check]
BY_NAME = {m.NAME: m for m in MODULES}


class ToolError(Exception):
    """A user-facing tool error; `key` names the message under errors.<key> in locales."""

    def __init__(self, key, **values):
        super().__init__(key)
        self.key = key
        self.values = values


def result(data, is_error=False):
    """MCP tool result: the same object as text (for any client) and as structuredContent."""
    return {
        "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=1)}],
        "structuredContent": data,
        "isError": is_error,
    }
