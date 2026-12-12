# ai-pm-delivery-kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-21%20unittest-22C55E.svg)](tests/)
[![Skills](https://img.shields.io/badge/Cross--Agent%20Skills-5%20Included-16A34A.svg)](#skills-矩阵)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20Stdlib-0EA5E9.svg)](#确定性-cli-工具集)

**把 Agent 需求拆成可执行任务，验证完成质量，检查发布内容。**

> [English README (README.md)](README.md) · 配套方法论：[AI-Agent-Product-Handbook](https://github.com/lucasxing1/AI-Agent-Product-Handbook)

5 个技能配套 4 个 Python 标准库工具。建议先用 [Agent 评测表](skills/agent-eval-scorecard/SKILL.md) 检查任务通过率、成本和延迟。仓库提供可选的 [CI 模板](templates/github-actions-ci.yml)，下方命令可直接在本地执行。对外发布前还需要人工复核。

---

## 总体架构

```mermaid
flowchart LR
  A["Intent (需求意图)"] --> B["PRD Critic & Swimlane (PRD 对抗评审与泳道图)"]
  B --> C["Full-Stack Delivery (四象限全栈交付)"]
  C --> D["Deterministic Tools (确定性工具)"]
  D --> E["Eval & Privacy Gate (评估与隐私门禁)"]
  E -- "FAIL (exit 1)" --> C
  E -- "PASS (exit 0)" --> F["Public Release (公开交付)"]
```

1. **需求意图 → PRD 对抗评审**：在写代码前检查范围边界、异常恢复、DRI 归属矩阵，并生成 Mermaid / Draw.io 泳道图。
2. **四象限全栈交付**：按产品、设计、研发、验证四个象限协同推进，贯彻克制 UI 与风险分级验证。
3. **确定性工具接管**：将 `Decimal` 精确对账、5 维评分门禁、链接与规范校验交给 Python 标准库 CLI，而非大模型自由发挥。
4. **评估与隐私门禁**：在任何提交或发布前强制校验通过率、P95 延迟、平均成本以及密钥/PII/路径扫描。

---

## 30 秒快速开始

```bash
git clone https://github.com/lucasxing1/ai-pm-delivery-kit.git
cd ai-pm-delivery-kit

# 1. 安装全部 5 个跨 Agent Skill（可先用 --dry-run 预览）
bash scripts/install_skills.sh --target claude --dry-run

# 2. 校验 Skill 规范、扫描隐私风险并运行单元测试
python3 tools/validate_skills.py --root .
python3 tools/privacy_guard.py --root .
python3 -m unittest discover -s tests -v
```

---

## Skills 矩阵

| Skill | 核心定位 | 渐进式披露资产 | 对应门禁 / 工具 |
|---|---|---|---|
| [`fullstack-pm-delivery`](skills/fullstack-pm-delivery/SKILL.md) | 四象限协作协议、克制 UI 规范与风险分级验证 | `references/{product,design,engineering,verification}.md` | `privacy_guard.py` |
| [`prd-critic-and-swimlane`](skills/prd-critic-and-swimlane/SKILL.md) | 对抗式 PRD 评审、DRI 权责矩阵与可编辑泳道图 | `references/prd-rubric.md`, `templates/swimlane-template.drawio` | `validate_skills.py` |
| [`agent-eval-scorecard`](skills/agent-eval-scorecard/SKILL.md) | 5 维质量评分表 + 离线通过率 / 延迟 / 成本门禁 | `references/eval-rubric.md` | `eval_agent_runs.py` |
| [`b2b-order-reconcile`](skills/b2b-order-reconcile/SKILL.md) | 采购单与预留单 SKU 对账及 `Decimal` 独立校验规则 | `SKILL.md` 内置升级处理表 | `reconcile_orders.py` |
| [`public-release-guard`](skills/public-release-guard/SKILL.md) | 开源发布前密钥、PII、本地路径与自定义词表门禁 | [`PRIVACY_CHECKLIST.md`](PRIVACY_CHECKLIST.md) | `privacy_guard.py` |

---

## 可运行 CLI 工具与实测输出

[`tools/`](tools/) 下全部 4 个工具均**仅依赖 Python 3 标准库**，无需额外安装第三方包。

### 1. 确定性订单对账 (`tools/reconcile_orders.py`)

使用 `decimal.Decimal`（杜绝浮点精度误差）比对采购单（PO）与供应商预留单（Reservation），完成 SKU 匹配、字段差异定位、单边缺失识别以及双表独立的 `qty * unit_price == line_total` 复核。

任一文件中出现重复 SKU 时，报告保留全部明细并标记 `DUPLICATE_SKU`，总额和差额都留待复核。将[合成供货单](examples/duplicate_reservation.csv)的两行交换顺序，配合[示例采购单](examples/duplicate_po.csv)可以验证结果不变。数量与单价最多支持六位小数，行总额精确到分，数值绝对值须小于 10¹²。

```bash
python3 tools/reconcile_orders.py \
  --po examples/sample_po.csv \
  --reservation examples/sample_reservation.csv \
  --format markdown
```

**实测输出：**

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

同时支持 `--format json` 和 `--out <文件路径>`。

### 2. 离线 Agent 评估门禁 (`tools/eval_agent_runs.py`)

对 JSONL 运行日志进行 5 维质量均分（准确性、完整性、清晰度、可执行性、简洁度）、任务通过率、P95 延迟与平均单次成本门禁校验。通过返回退出码 `0`，不达标返回 `1`。

```bash
python3 tools/eval_agent_runs.py \
  --input examples/sample_agent_runs.jsonl \
  --min-pass-rate 0.80 \
  --max-p95-ms 3500 \
  --max-avg-cost 0.05 \
  --format markdown
```

**实测输出：**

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

### 3. 公开发布隐私与密钥门禁 (`tools/privacy_guard.py`)

自动跳过 `.git/` 与二进制文件，扫描私钥、API Token、手机号、邮箱、本机用户目录路径及自定义 `--blocklist` 敏感词。无命中返回 `0`，发现风险返回 `1`。

```bash
python3 tools/privacy_guard.py --root . --format text
```

### 4. Skill 规范与链接校验 (`tools/validate_skills.py`)

检查所有 `skills/*/SKILL.md` 的 YAML Frontmatter（`name`、`description`）、`<= 180` 行上下文预算，以及全部相对路径 Markdown 链接是否指向真实文件。

```bash
python3 tools/validate_skills.py --root .
```

---

## 跨 Agent 兼容性

所有 Skill 遵循通用的 `SKILL.md` + `references/` + `templates/` 结构，可通过 [`scripts/install_skills.sh`](scripts/install_skills.sh) 一键安装：

| Coding Agent | 安装命令 | 安装目录 |
|---|---|---|
| **Claude Code** | `bash scripts/install_skills.sh --target claude` | `~/.claude/skills` |
| **OpenAI Codex** | `bash scripts/install_skills.sh --target codex` | `~/.codex/skills` |
| **Universal Agents** | `bash scripts/install_skills.sh --target agents` | `~/.agents/skills` |
| **Cursor** | `bash scripts/install_skills.sh --target cursor` | `~/.cursor/skills` |
| **Antigravity / 自定义** | 将 `skills/*` 复制到工作区 `.agents/skills/` | `<workspace>/.agents/skills` |

---

## 隐私与原创声明

- **100% 原创实现**：本仓库的全部 Skills、CLI 工具、模板、测试用例与文档均为从零原创编写。
- **零涉密内容**：不包含任何雇主名称、内部平台代号、真实订单数据或个人敏感凭证。
- **纯合成示例**：`examples/` 下的 CSV 与 JSONL 均为专用于本地验证的合成样本。
- 发布前请对照完成 [`PRIVACY_CHECKLIST.md`](PRIVACY_CHECKLIST.md)。

## 开源协议

基于 [MIT License](LICENSE) 开源。Copyright (c) 2026 Lucas.
