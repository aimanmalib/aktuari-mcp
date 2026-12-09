"""Settings: aktuari_mcp/config.json, with environment overrides named in the file itself."""

import json
import os
import pathlib

_DIR = pathlib.Path(__file__).resolve().parent


def load(environ=None):
    env = os.environ if environ is None else environ
    with open(_DIR / "config.json", encoding="utf-8") as fh:
        cfg = json.load(fh)
    names = cfg["env"]
    if env.get(names["base"]):
        cfg["site"]["base"] = env[names["base"]].rstrip("/")
    if env.get(names["cmc_base"]):
        cfg["cmc"]["base"] = env[names["cmc_base"]].rstrip("/")
    cache = env.get(names["cache"]) or cfg["cache"]["dir"]
    cfg["cache"]["dir"] = os.path.expanduser(cache)
    lang = (env.get(names["lang"]) or cfg["default_lang"]).lower()
    cfg["lang"] = lang if (_DIR / "locales" / f"{lang}.json").is_file() else cfg["default_lang"]
    return cfg
