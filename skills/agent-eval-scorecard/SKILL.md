---
name: agent-eval-scorecard
description: Evaluate AI agent outputs and offline JSONL runs against a 5-axis quality rubric (Accuracy, Completeness, Clarity, Actionability, Conciseness) plus pass-rate, P95 latency, and cost release gates.
---

# Agent Eval Scorecard

Measure agent releases systematically before shipping. Never rely on ad-hoc spot checks or average satisfaction scores alone.

## 1. Five-Axis Quality Rubric

Score every evaluation sample from `1` to `5` using [references/eval-rubric.md](references/eval-rubric.md):

1. **Accuracy**: Grounded facts, valid tool parameters, zero fabricated metrics or citations.
2. **Completeness**: All required user sub-tasks and constraints addressed.
3. **Clarity**: Structured formatting, explicit distinction between facts and assumptions.
4. **Actionability**: Concrete next steps, exact commands, or unambiguous confirmation prompts.
5. **Conciseness**: Zero filler, no repetitive boilerplate, optimal signal-to-token ratio.

## 2. Offline Release Gate Operator

Run the deterministic evaluator in [../../tools/eval_agent_runs.py](../../tools/eval_agent_runs.py):

```bash
python3 tools/eval_agent_runs.py \
  --input examples/sample_agent_runs.jsonl \
  --min-pass-rate 0.80 \
  --max-p95-ms 3500 \
  --max-avg-cost 0.05
```

## 3. Release Decision Rules

- **PASS**: All three quantitative gates (`pass_rate`, `p95_latency_ms`, `avg_cost_usd`) pass AND no critical safety or accuracy regression appears in failed rows.
- **FAIL**: Exit code `1` blocks release. Inspect failed run IDs, categorize root cause (`intent`, `tool_args`, `policy`, `latency`), and add regression samples before re-running.
