"""Scoring for the eval: read the `ANSWER:` line, compare it with the answer key within the tolerance for its kind."""

import re

_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def parse_answer(text):
    """The number on the last `ANSWER:` line (commas, '#', '%' and units ignored), or None when there is none."""
    lines = [l for l in (text or "").splitlines() if re.match(r"\s*\**\s*ANSWER\s*:", l, re.I)]
    if not lines:
        return None
    rest = lines[-1].split(":", 1)[1].replace(",", "")
    m = _NUM.search(rest)
    return float(m.group(0)) if m else None


def correct(value, truth, tol):
    """True when `value` is within `tol` of `truth`: tol = {"abs": a} and/or {"rel": r} (either bound passes)."""
    if value is None:
        return False
    gap = abs(value - float(truth))
    if gap <= float(tol.get("abs", 0)) + 1e-9:
        return True
    rel = tol.get("rel")
    return rel is not None and float(truth) != 0 and gap / abs(float(truth)) <= float(rel) + 1e-12


def score_run(answer_text, truth, kind, tolerances, tool_calls, server_name):
    value = parse_answer(answer_text)
    prefix = f"mcp__{server_name}__"
    used = [c for c in tool_calls if c["name"].startswith(prefix)]
    return {
        "answer_value": value,
        "has_answer_line": value is not None,
        "correct": correct(value, truth, tolerances[kind]),
        "tool_called": bool(used),
        "tools_used": sorted({c["name"][len(prefix):] for c in used}),
    }
