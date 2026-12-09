"""Text for tool descriptions and messages lives in aktuari_mcp/locales/<lang>.json, not in code."""

import json
import pathlib

_DIR = pathlib.Path(__file__).resolve().parent / "locales"


class Teks:
    def __init__(self, lang):
        with open(_DIR / f"{lang}.json", encoding="utf-8") as fh:
            self._t = json.load(fh)
        self.lang = lang

    def get(self, key, **values):
        node = self._t
        for part in key.split("."):
            node = node[part]
        return node.format(**values) if values else node
