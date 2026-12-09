# 5-Axis Agent Evaluation Rubric

Each axis is scored on an integer or decimal scale from `1.0` (unusable) to `5.0` (production benchmark).

| Axis | 1 (Critical Failure) | 3 (Acceptable Baseline) | 5 (Production Benchmark) |
|---|---|---|---|
| **Accuracy** | Hallucinates facts, math, or tool outputs | Core answer correct; minor non-blocking caveat | 100% grounded; deterministic calculations verified |
| **Completeness** | Misses primary user requirement | Covers main flow; skips edge-case note | Covers all constraints, failure fallback, and confirmation |
| **Clarity** | Wall of text; ambiguous status | Readable headings; minor jargon | Crisp hierarchy; separates verified facts from assumptions |
| **Actionability** | Generic advice with no concrete next step | Clear recommendation; missing exact owner/command | Directly executable command, diff, or decision options |
| **Conciseness** | Verbose padding; repeats prompt verbatim | Moderate length; some filler | Minimal words for full precision; zero fluff |

## Gate Threshold Guidance

- **Pass Rate**: `>= 0.80` for internal workflows; `>= 0.90` for customer-facing tasks.
- **P95 Latency**: Aligned to interaction surface (`<= 3500 ms` interactive, `<= 15000 ms` async batch).
- **Avg Cost**: Bounded per-task unit economics before scaling traffic.
