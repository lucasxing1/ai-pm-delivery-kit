# ai-pm-delivery-kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-21%20unittest-22C55E.svg)](tests/)
[![Skills](https://img.shields.io/badge/Cross--Agent%20Skills-5%20Included-16A34A.svg)](#skills-matrix)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20Stdlib-0EA5E9.svg)](#runnable-cli-tools--expected-output)

**Build an agent, test its behavior, and review what it can publish.**

> [中文文档 (README.zh-CN.md)](README.zh-CN.md) · Companion Methodology: [AI-Agent-Product-Handbook](https://github.com/lucasxing1/AI-Agent-Product-Handbook)

Five skills pair practical review instructions with four standard-library Python tools. Start with the [agent scorecard](skills/agent-eval-scorecard/SKILL.md) to evaluate task success, cost and latency. A [CI template](templates/github-actions-ci.yml) is included for adaptation. The checks below run locally and still require a human review before publication.

---

## Architecture

```mermaid
flowchart LR
  A["Intent"] --> B["PRD Critic & Swimlane"]
  B --> C["Full-Stack Delivery"]
  C --> D["Deterministic Tools"]
  D --> E["Eval & Privacy Gate"]
  E -- "FAIL (exit 1)" --> C
  E -- "PASS (exit 0)" --> F["Public Release"]
```

1. **Intent → PRD Critic**: Challenge scope, failure modes, DRI ownership, and Draw.io/Mermaid swimlanes before writing code.
2. **Full-Stack Delivery**: Execute across Product, Design, Engineering, and Verification quadrants with restrained UI standards.
3. **Deterministic Tools**: Offload `Decimal` financial reconciliation, rubric scoring, and link checks from LLM token prediction to Python stdlib CLIs.
4. **Eval & Privacy Gate**: Enforce pass-rate, P95 latency, cost budgets, and secret/PII scans before any release.

---

## 30-Second Quickstart

```bash
git clone https://github.com/lucasxing1/ai-pm-delivery-kit.git
cd ai-pm-delivery-kit

# 1. Install all 5 skills into your coding agent (preview first with --dry-run)
bash scripts/install_skills.sh --target claude --dry-run

# 2. Validate skills, privacy hygiene, and run the test suite
python3 tools/validate_skills.py --root .
python3 tools/privacy_guard.py --root .
python3 -m unittest discover -s tests -v
```

---

## Skills Matrix

| Skill | Purpose | Progressive-Disclosure Assets | Primary Gate / Operator |
|---|---|---|---|
| [`fullstack-pm-delivery`](skills/fullstack-pm-delivery/SKILL.md) | Four-quadrant collaboration, restrained UI, risk-tiered verification | `references/{product,design,engineering,verification}.md` | `privacy_guard.py` |
| [`prd-critic-and-swimlane`](skills/prd-critic-and-swimlane/SKILL.md) | Adversarial PRD critique, DRI matrix, Mermaid & Draw.io flows | `references/prd-rubric.md`, `templates/swimlane-template.drawio` | `validate_skills.py` |
| [`agent-eval-scorecard`](skills/agent-eval-scorecard/SKILL.md) | 5-axis output rubric + offline pass-rate/latency/cost gate | `references/eval-rubric.md` | `eval_agent_runs.py` |
| [`b2b-order-reconcile`](skills/b2b-order-reconcile/SKILL.md) | PO vs. Reservation SKU matching & exact `Decimal` math checks | Escalation matrix inside `SKILL.md` | `reconcile_orders.py` |
| [`public-release-guard`](skills/public-release-guard/SKILL.md) | Pre-publish secret, PII, local-path & blocklist verification | [`PRIVACY_CHECKLIST.md`](PRIVACY_CHECKLIST.md) | `privacy_guard.py` |

---

## Runnable CLI Tools & Expected Output

All 4 operators under [`tools/`](tools/) run on **Python 3 standard library only** (`pip install` not required).

### 1. Deterministic Order Reconciliation (`tools/reconcile_orders.py`)

Reconciles a Purchase Order CSV against a supplier Reservation CSV using `decimal.Decimal` (zero binary-float drift), checking SKU matches, field diffs, single-sided rows, and independent `qty * unit_price == line_total` math on both sheets.

If either source repeats a SKU, the report preserves all lines for review, returns `DUPLICATE_SKU` and withholds both totals and the variance. Reverse the rows in [this synthetic supplier file](examples/duplicate_reservation.csv) to reproduce the same decision. Use [this PO](examples/duplicate_po.csv) as the other input. Quantities and prices support up to six decimal places. Line totals must resolve to cents. Absolute numeric values must be below 10¹².

```bash
python3 tools/reconcile_orders.py \
  --po examples/sample_po.csv \
  --reservation examples/sample_reservation.csv \
  --format markdown
```

**Observed Output:**

```markdown
# Order Reconciliation Report

- **Total SKUs**: 7
- **Matched**: 2
- **Discrepancies**: 5
- **PO Grand Total**: 1228.88
- **Reservation Grand Total**: 1083.95
- **Net Variance (Reservation - PO)**: -144.93

| SKU | Item | Status | PO Qty | Res Qty | PO Price | Res Price | PO Total | Res Total | Notes |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| SKU-1001 | Ergonomic Keyboard | MATCHED | 10 | 10 | 45.00 | 45.00 | 450.00 | 450.00 | OK |
| SKU-1002 | USB-C Hub Pro | QTY_MISMATCH | 8 | 6 | 29.50 | 29.50 | 236.00 | 177.00 | Qty diff (8 vs 6); Total diff (236.00 vs 177.00) |
| SKU-1003 | 27-Inch Monitor Stand | PRICE_MISMATCH | 4 | 4 | 39.99 | 42.50 | 159.96 | 170.00 | Unit price diff (39.99 vs 42.50); Total diff (159.96 vs 170.00) |
| SKU-1004 | Acoustic Desk Panel | ARITHMETIC_ERROR | 3 | 3 | 12.34 | 12.34 | 37.02 | 37.05 | Reservation math error: 3 * 12.34 = 37.02 != 37.05 |
| SKU-1005 | Wireless Presenter | PO_ONLY | 12 | - | 18.00 | - | 216.00 | - | Missing from Reservation sheet |
| SKU-1006 | Laptop Riser Alloy | RESERVATION_ONLY | - | 5 | - | 24.00 | - | 120.00 | Missing from Purchase Order |
| SKU-1007 | Dual-Arm Clamp | MATCHED | 2 | 2 | 64.95 | 64.95 | 129.90 | 129.90 | OK |
```

Supports `--format json` and `--out <path>`.

### 2. Offline Agent Eval Release Gate (`tools/eval_agent_runs.py`)

Evaluates JSONL agent execution logs across 5 rubric axes (`accuracy`, `completeness`, `clarity`, `actionability`, `conciseness`), pass rate, P95 latency, and average unit cost. Exits `0` on `PASS` or `1` on `FAIL`.

```bash
python3 tools/eval_agent_runs.py \
  --input examples/sample_agent_runs.jsonl \
  --min-pass-rate 0.80 \
  --max-p95-ms 3500 \
  --max-avg-cost 0.05 \
  --format markdown
```

**Observed Output:**

```markdown
# Agent Evaluation Scorecard (PASS)

- **Runs**: 9/10 passed
- **P50 Latency**: 1150.0 ms
- **Total Cost**: $0.1850
- **Overall 5-Axis Rubric Average**: 4.52/5.00

## Release Gates

| Gate | Actual | Threshold | Status |
|---|---:|---:|---|
| Pass Rate | 90.00% | >= 0.80 | PASS |
| P95 Latency (ms) | 3480 | <= 3500 | PASS |
| Avg Cost (USD) | $0.0185 | <= 0.0500 | PASS |

## 5-Axis Rubric Averages

| Axis | Avg Score (1-5) |
|---|---:|
| Accuracy | 4.60 |
| Completeness | 4.50 |
| Clarity | 4.60 |
| Actionability | 4.50 |
| Conciseness | 4.40 |

- **Failed Run IDs**: run-005
```

### 3. Pre-Publish Privacy & Secret Guard (`tools/privacy_guard.py`)

Scans repository files (skipping `.git/` and binary files) for private keys, API tokens, CN mobile numbers, email addresses, local machine home paths, and optional `--blocklist` terms. Exits `0` when clean or `1` if violations are detected.

```bash
python3 tools/privacy_guard.py --root . --format text
```

### 4. Skill Structure & Link Validator (`tools/validate_skills.py`)

Verifies every `skills/*/SKILL.md` YAML frontmatter (`name`, `description`), enforces the `<= 180` line context budget, and checks that all relative Markdown links resolve to existing files.

```bash
python3 tools/validate_skills.py --root .
```

---

## Cross-Agent Compatibility

Each skill follows the portable `SKILL.md` + `references/` + `templates/` convention and installs cleanly via [`scripts/install_skills.sh`](scripts/install_skills.sh):

| Coding Agent | Install Command | Target Directory |
|---|---|---|
| **Claude Code** | `bash scripts/install_skills.sh --target claude` | `~/.claude/skills` |
| **OpenAI Codex** | `bash scripts/install_skills.sh --target codex` | `~/.codex/skills` |
| **Universal Agents** | `bash scripts/install_skills.sh --target agents` | `~/.agents/skills` |
| **Cursor** | `bash scripts/install_skills.sh --target cursor` | `~/.cursor/skills` |
| **Antigravity / Custom** | Copy `skills/*` into your workspace `.agents/skills/` | `<workspace>/.agents/skills` |

---

## Privacy & Originality Policy

- **100% Original Work**: All skills, CLI operators, templates, tests, and documentation in this repository are written from scratch.
- **Zero Confidential Material**: Contains no employer names, internal platforms, real customer records, or private credentials.
- **Synthetic Fixtures Only**: All CSV and JSONL files under `examples/` are synthetic data constructed strictly for verification.
- See [`PRIVACY_CHECKLIST.md`](PRIVACY_CHECKLIST.md) for the mandatory pre-release checklist.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Lucas.
