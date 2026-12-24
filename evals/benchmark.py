#!/usr/bin/env python3
"""Combine the grading.json files of one iteration into benchmark.json and benchmark.md.

Usage: python3 -B evals/benchmark.py <iteration-dir>

If <iteration-dir>/notes.md exists, benchmark.md ends with its text.
"""

import json
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def main(iteration: str) -> int:
    it = Path(iteration)
    rows: list[dict[str, Any]] = []
    for g in it.glob("eval-*/*/run-*/grading.json"):
        d = json.loads(g.read_text())
        t = g.parent / "timing.json"
        timing = json.loads(t.read_text()) if t.exists() else {}
        s = g.parent / "outputs/summary.json"
        summary = json.loads(s.read_text()) if s.exists() else {}
        rows.append(
            {
                "eval_id": d["eval_id"],
                "eval": d["eval_name"],
                "harness": d["harness"],
                **d["summary"],
                "seconds": timing.get("total_duration_seconds"),
                "turns": timing.get("turns"),
                "tokens": timing.get("total_tokens"),
                "tokens_by_kind": timing.get("tokens"),
                "by_model": timing.get("by_model"),
                "cost_usd": timing.get("cost_usd"),
                "peak_context": summary.get("peak_context"),
                "failed_expectations": [e["text"] for e in d["expectations"] if not e["passed"]],
            }
        )
    rows.sort(key=lambda r: (r["eval_id"], r["harness"]))
    summary = {}
    for h in sorted({r["harness"] for r in rows}):
        hr = [r for r in rows if r["harness"] == h]
        secs = [r["seconds"] for r in hr if r["seconds"] is not None]
        costs = [r["cost_usd"] for r in hr if r["cost_usd"] is not None]
        summary[h] = {
            "runs": len(hr),
            "passed": sum(r["passed"] for r in hr),
            "total": sum(r["total"] for r in hr),
            "mean_pass_rate": round(statistics.mean(r["pass_rate"] for r in hr), 3),
            "mean_seconds": round(statistics.mean(secs), 1) if secs else None,
            "cost_usd": round(sum(costs), 2) if costs else None,
        }
    out = {
        "skill_name": "sdd",
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "summary": summary,
        "runs": rows,
    }
    (it / "benchmark.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    dash = lambda v, f="{}": "—" if v is None else f.format(v)
    md = [
        f"# Benchmark: {it.name}",
        "",
        f"Date: {out['date']}",
        "",
        "## Summary",
        "",
        "| Harness | Runs | Expectations passed | Mean pass rate | Mean time | Cost (USD) |",
        "|---|---|---|---|---|---|",
    ]
    for h, s in summary.items():
        md.append(
            f"| {h} | {s['runs']} | {s['passed']}/{s['total']} | {s['mean_pass_rate']:.0%} | {dash(s['mean_seconds'], '{}s')} | {dash(s['cost_usd'])} |"
        )
    md += [
        "",
        "## Runs",
        "",
        "| Eval | Harness | Passed | Turns | Time | Tokens | Peak context | Cost (USD) | Failed expectations |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        md.append(
            f"| {r['eval_id']} {r['eval']} | {r['harness']} | {r['passed']}/{r['total']} | {dash(r['turns'])} | {dash(r['seconds'], '{}s')} "
            f"| {dash(r['tokens'], '{:,}')} | {dash(r['peak_context'], '{:,}')} | {dash(r['cost_usd'])} | {'; '.join(r['failed_expectations']) or '—'} |"
        )
    notes = it / "notes.md"
    if notes.exists():
        md += ["", notes.read_text().strip()]
    (it / "benchmark.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
