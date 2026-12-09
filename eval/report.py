"""Builds eval/summary.json and the tables in docs/EVAL.md from the run files (eval/runs/*.json) only."""

import json
import pathlib
import re


def load_runs(here):
    return [json.loads(f.read_text()) for f in sorted((here / "runs").glob("*.json"))]


def summarize(runs):
    w = [r for r in runs if r["arm"] == "with_tool"]
    wo = [r for r in runs if r["arm"] == "without_tool"]
    ok = lambda rs: sum(1 for r in rs if r["score"] and r["score"]["correct"])  # noqa: E731
    models = sorted({r["model_requested"] for r in runs})
    by_model = {m: {"with": [ok([r for r in w if r["model_requested"] == m]), sum(r["model_requested"] == m for r in w)],
                    "without": [ok([r for r in wo if r["model_requested"] == m]),
                                sum(r["model_requested"] == m for r in wo)]} for m in models}
    questions = sorted({r["question"] for r in runs})
    by_q = {q: {"truth": next(r["truth"] for r in runs if r["question"] == q),
                "with": [ok([r for r in w if r["question"] == q]), sum(r["question"] == q for r in w)],
                "without": [ok([r for r in wo if r["question"] == q]), sum(r["question"] == q for r in wo)]}
            for q in questions}
    return {
        "runs_with": len(w), "runs_without": len(wo),
        "correct_with": ok(w), "correct_without": ok(wo),
        "tool_called_with": sum(1 for r in w if r["score"] and r["score"]["tool_called"]),
        "failed_with": sum(1 for r in w if r["error"]), "failed_without": sum(1 for r in wo if r["error"]),
        "answer_line_with": sum(1 for r in w if r["score"] and r["score"]["has_answer_line"]),
        "answer_line_without": sum(1 for r in wo if r["score"] and r["score"]["has_answer_line"]),
        "snapshot": sorted({r["snapshot"] for r in runs}),
        "models": models,
        "models_reported": sorted({r["model"] for r in runs if r.get("model")}),
        "claude_code_version": sorted({str(r["init"]["claude_code_version"]) for r in runs}),
        "api_key_sources": sorted({str(r["init"]["apiKeySource"]) for r in runs}),
        "by_model": by_model, "by_question": by_q,
    }


def _frac(p):
    return f"{p[0]} of {p[1]}"


def markdown(s, runs):
    lines = [
        f"- Runs: {s['runs_with'] + s['runs_without']} ({s['runs_with']} with the tool, {s['runs_without']} without it), "
        f"models {', '.join('`' + m + '`' for m in s['models'])}; failed to finish: {s['failed_with']} with, "
        f"{s['failed_without']} without.",
        f"- Correct answers: **{s['correct_with']} of {s['runs_with']} with the tool**, "
        f"**{s['correct_without']} of {s['runs_without']} without it**.",
        f"- Tool called before the answer: {s['tool_called_with']} of {s['runs_with']} runs with the tool.",
        f"- Answer key snapshot: {', '.join(s['snapshot'])}. Claude Code {', '.join(s['claude_code_version'])}; "
        f"`apiKeySource` in every run: {', '.join('`' + a + '`' for a in s['api_key_sources'])}.",
        "",
        "| Model | With the tool: correct | Without it: correct |",
        "|---|---|---|",
    ]
    lines += [f"| `{m}` | {_frac(v['with'])} | {_frac(v['without'])} |" for m, v in s["by_model"].items()]
    lines += ["", "| Question | Answer key | With the tool: correct | Without it: correct |", "|---|---|---|---|"]
    lines += [f"| {q} | {v['truth']} | {_frac(v['with'])} | {_frac(v['without'])} |" for q, v in s["by_question"].items()]
    runs_md = ["| Run | Model | Arm | Tools used | Answer | Key | Correct | Run |", "|---|---|---|---|---|---|---|---|"]
    for r in runs:
        sc = r["score"] or {}
        v = sc.get("answer_value")
        runs_md.append(f"| {r['id']} | `{r['model_requested']}` | {r['arm'].replace('_', ' ')} | "
                       f"{', '.join(sc.get('tools_used') or []) or '-'} | {'-' if v is None else f'{v:g}'} | "
                       f"{r['truth']} | {'yes' if sc.get('correct') else 'no'} | {'failed' if r['error'] else 'ok'} |")
    return "\n".join(lines), "\n".join(runs_md)


def _put(text, name, block):
    pat = re.compile(rf"(<!-- {name}:start -->\n)(?:.*?\n)?(<!-- {name}:end -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"docs/EVAL.md has no {name} markers")
    return pat.sub(lambda m: m.group(1) + block + "\n" + m.group(2), text)


def write(here, doc):
    runs = load_runs(here)
    s = summarize(runs)
    (here / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    summary_md, runs_md = markdown(s, runs)
    if doc.exists():
        doc.write_text(_put(_put(doc.read_text(), "summary", summary_md), "runs", runs_md))
    return s
