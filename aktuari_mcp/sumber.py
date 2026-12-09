"""Client for Aktuari's public, published files: fetch with a size cap, file cache with a TTL.

The base URL may be https://… (the live site) or file://… (a recorded copy, used by the tests). Paths come from the
site's own pages (the JSON in <script class="search-data"> / "client-data"), never hard-coded here.
"""

import csv
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


class SumberError(Exception):
    """The site could not be read; `kind` picks the message in locales (errors.<kind>)."""

    def __init__(self, kind, detail=""):
        super().__init__(f"{kind}: {detail}")
        self.kind = kind
        self.detail = detail


def log(msg):
    print(f"aktuari-mcp: {msg}", file=sys.stderr, flush=True)


class Sumber:
    def __init__(self, cfg):
        self.base = cfg["site"]["base"].rstrip("/")
        self.cache_dir = pathlib.Path(cfg["cache"]["dir"])
        self.ttl = int(cfg["cache"]["ttl_seconds"])
        self.http = cfg["http"]
        self._memo = {}

    def url(self, path):
        return self.base + path

    def _local(self, path):
        """file:// base: drop the cache-busting query and map a page path "/x/" to "/x/index.html"."""
        root = urllib.parse.urlparse(self.base).path
        rel = urllib.parse.urlparse(path).path
        if rel.endswith("/"):
            rel += "index.html"
        return pathlib.Path(urllib.parse.unquote(root + rel))

    def fetch(self, path):
        if path in self._memo:
            return self._memo[path]
        if self.base.startswith("file://"):
            f = self._local(path)
            if not f.is_file():
                raise SumberError("not_found", path)
            data = f.read_bytes()
        else:
            data = self._cached(path)
        self._memo[path] = data
        return data

    def _cached(self, path):
        key = hashlib.sha256(self.url(path).encode()).hexdigest()[:32]
        f = self.cache_dir / key
        try:
            if time.time() - f.stat().st_mtime < self.ttl:
                return f.read_bytes()
        except OSError:
            pass
        data = self._download(path)
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_bytes(data)
            os.replace(tmp, f)
        except OSError as e:
            log(f"cache write skipped: {e}")
        return data

    def _download(self, path):
        cap = int(self.http["max_bytes"])
        req = urllib.request.Request(self.url(path), headers={"User-Agent": self.http["user_agent"]})
        try:
            with urllib.request.urlopen(req, timeout=float(self.http["timeout_seconds"])) as r:
                data = r.read(cap + 1)
        except urllib.error.HTTPError as e:
            raise SumberError("not_found" if e.code == 404 else "unreachable", f"HTTP {e.code} {path}") from None
        except (urllib.error.URLError, OSError) as e:
            raise SumberError("unreachable", f"{path}: {e}") from None
        if len(data) > cap:
            raise SumberError("too_large", path)
        log(f"fetched {path} ({len(data)} bytes)")
        return data

    def json(self, path):
        try:
            return json.loads(self.fetch(path).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise SumberError("bad_data", f"{path}: {e}") from None

    def csv(self, path):
        """Rows of a published CSV file as dicts (header names as keys, values as strings)."""
        try:
            return list(csv.DictReader(io.StringIO(self.fetch(path).decode("utf-8"))))
        except (UnicodeDecodeError, csv.Error) as e:
            raise SumberError("bad_data", f"{path}: {e}") from None

    def page_data(self, page, cls):
        """The JSON inside <script class="<cls>"> on a site page (how the site configures its own scripts)."""
        html = self.fetch(page).decode("utf-8", errors="replace")
        pat = r'<script[^>]*class="' + re.escape(cls) + r'"[^>]*>(.*?)</script>'
        m = re.search(pat, html, re.S)
        if not m:
            raise SumberError("bad_data", f"{page}: no {cls}")
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError as e:
            raise SumberError("bad_data", f"{page}: {cls}: {e}") from None
