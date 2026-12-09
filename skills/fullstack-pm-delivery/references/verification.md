# Verification Quadrant Reference

## Risk-Tiered Verification Matrix

| Tier | Change Scope | Mandatory Gate |
|---|---|---|
| **Tier 1 (Low)** | Documentation, copy, static assets | Markdown link check, privacy scan, formatting check |
| **Tier 2 (Medium)** | CLI options, UI components, non-financial transforms | Unit tests, fixture smoke runs, edge-case checks |
| **Tier 3 (High)** | Pricing/reconciliation math, auth, persistence, release gates | Full unit + negative tests, `Decimal` precision checks, rollback notes, privacy scan |

## Evidence Standard

A task is complete only when:
1. Every check matching its risk tier ran **after** the final edit.
2. Exact command outputs and pass/fail counts are observed directly.
3. Any skipped or scoped check is explicitly reported as a remaining gap.
