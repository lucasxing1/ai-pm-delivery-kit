#!/usr/bin/env python3
"""Offline agent evaluation scorecard and release gate CLI."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Dict, List, Optional

RUBRIC_AXES = ("accuracy", "completeness", "clarity", "actionability", "conciseness")


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, math.ceil(pct * len(ordered)) - 1)
    return float(ordered[idx])


def load_runs(path: Path) -> List[Dict[str, object]]:
    if not path.is_file():
        raise FileNotFoundError(f"Input JSONL not found: {path}")

    runs: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {line_no}: {exc}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Expected JSON object at line {line_no}")
            for required in ("run_id", "passed", "latency_ms", "cost_usd", "scores"):
                if required not in record:
                    raise ValueError(f"Missing field {required!r} at line {line_no}")
            scores = record["scores"]
            if not isinstance(scores, dict):
                raise ValueError(f"Field 'scores' must be an object at line {line_no}")
            for axis in RUBRIC_AXES:
                if axis not in scores:
                    raise ValueError(f"Missing rubric axis {axis!r} at line {line_no}")
            runs.append(record)

    if not runs:
        raise ValueError(f"No evaluation records found in {path}")
    return runs


def evaluate_runs(
    runs: List[Dict[str, object]],
    min_pass_rate: float,
    max_p95_ms: float,
    max_avg_cost: float,
) -> Dict[str, object]:
    total = len(runs)
    passed_count = sum(1 for r in runs if bool(r["passed"]))
    pass_rate = passed_count / total

    latencies = [float(r["latency_ms"]) for r in runs]
    costs = [float(r["cost_usd"]) for r in runs]

    p50_ms = percentile(latencies, 0.50)
    p95_ms = percentile(latencies, 0.95)
    avg_cost = sum(costs) / total
    total_cost = sum(costs)

    axis_averages: Dict[str, float] = {}
    for axis in RUBRIC_AXES:
        axis_averages[axis] = round(
            sum(float(r["scores"][axis]) for r in runs) / total, 2  # type: ignore[index]
        )
    overall_rubric_avg = round(sum(axis_averages.values()) / len(RUBRIC_AXES), 2)

    gates = {
        "pass_rate": {
            "actual": round(pass_rate, 4),
            "threshold": f">= {min_pass_rate:.2f}",
            "passed": pass_rate >= min_pass_rate,
        },
        "p95_latency_ms": {
            "actual": round(p95_ms, 2),
            "threshold": f"<= {max_p95_ms:.0f}",
            "passed": p95_ms <= max_p95_ms,
        },
        "avg_cost_usd": {
            "actual": round(avg_cost, 4),
            "threshold": f"<= {max_avg_cost:.4f}",
            "passed": avg_cost <= max_avg_cost,
        },
    }

    overall_pass = all(bool(g["passed"]) for g in gates.values())
    failed_run_ids = [str(r["run_id"]) for r in runs if not bool(r["passed"])]

    return {
        "verdict": "PASS" if overall_pass else "FAIL",
        "total_runs": total,
        "passed_runs": passed_count,
        "failed_run_ids": failed_run_ids,
        "p50_latency_ms": round(p50_ms, 2),
        "total_cost_usd": round(total_cost, 4),
        "rubric_averages": axis_averages,
        "overall_rubric_avg": overall_rubric_avg,
        "gates": gates,
    }


def render_markdown(summary: Dict[str, object]) -> str:
    gates = summary["gates"]
    rubric = summary["rubric_averages"]
    assert isinstance(gates, dict) and isinstance(rubric, dict)

    lines = [
        f"# Agent Evaluation Scorecard ({summary['verdict']})",
        "",
        f"- **Runs**: {summary['passed_runs']}/{summary['total_runs']} passed",
        f"- **P50 Latency**: {summary['p50_latency_ms']} ms",
        f"- **Total Cost**: ${summary['total_cost_usd']:.4f}",
        f"- **Overall 5-Axis Rubric Average**: {summary['overall_rubric_avg']}/5.00",
        "",
        "## Release Gates",
        "",
        "| Gate | Actual | Threshold | Status |",
        "|---|---:|---:|---|",
        f"| Pass Rate | {gates['pass_rate']['actual']:.2%} | {gates['pass_rate']['threshold']} | {'PASS' if gates['pass_rate']['passed'] else 'FAIL'} |",
        f"| P95 Latency (ms) | {gates['p95_latency_ms']['actual']:.0f} | {gates['p95_latency_ms']['threshold']} | {'PASS' if gates['p95_latency_ms']['passed'] else 'FAIL'} |",
        f"| Avg Cost (USD) | ${gates['avg_cost_usd']['actual']:.4f} | {gates['avg_cost_usd']['threshold']} | {'PASS' if gates['avg_cost_usd']['passed'] else 'FAIL'} |",
        "",
        "## 5-Axis Rubric Averages",
        "",
        "| Axis | Avg Score (1-5) |",
        "|---|---:|",
    ]
    for axis in RUBRIC_AXES:
        lines.append(f"| {axis.capitalize()} | {rubric[axis]:.2f} |")

    failed_ids = summary["failed_run_ids"]
    if failed_ids:
        lines.extend(["", f"- **Failed Run IDs**: {', '.join(failed_ids)}"])
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate offline agent JSONL runs against rubric scores and release gates."
    )
    parser.add_argument("--input", required=True, type=Path, help="Path to agent runs JSONL")
    parser.add_argument(
        "--min-pass-rate", type=float, default=0.80, help="Minimum pass rate (0.0-1.0)"
    )
    parser.add_argument(
        "--max-p95-ms", type=float, default=3500.0, help="Maximum allowed P95 latency in ms"
    )
    parser.add_argument(
        "--max-avg-cost", type=float, default=0.05, help="Maximum allowed average cost in USD"
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown)",
    )
    args = parser.parse_args(argv)

    try:
        runs = load_runs(args.input)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    summary = evaluate_runs(
        runs,
        min_pass_rate=args.min_pass_rate,
        max_p95_ms=args.max_p95_ms,
        max_avg_cost=args.max_avg_cost,
    )

    if args.format == "json":
        print(json.dumps(summary, indent=2))
    else:
        print(render_markdown(summary), end="")

    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
