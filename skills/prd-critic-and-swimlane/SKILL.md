---
name: prd-critic-and-swimlane
description: Adversarial PRD critic and cross-functional swimlane generator verifying scope boundaries, failure modes, ownership matrices, testable acceptance criteria, and editable Draw.io or Mermaid flows.
---

# PRD Critic and Swimlane

Review Product Requirements Documents adversarially before engineering kickoff, and produce a clean cross-functional swimlane diagram.

## 1. Adversarial Critique Workflow

Load [references/prd-rubric.md](references/prd-rubric.md) and score the draft PRD across five mandatory lenses:

1. **Scope & Non-Goals**: Are out-of-scope items explicit enough to prevent mid-sprint scope creep?
2. **Failure Modes & Recovery**: Does every external call, missing input, and conflict path have a defined UX and system fallback?
3. **Determinism vs. Model Split**: Are math, permissions, and state mutations isolated from LLM free-form generation?
4. **Ownership Matrix (DRI)**: Does every handoff and alert have one named role accountable for resolution?
5. **Acceptance Criteria**: Can QA verify every requirement objectively (`PASS` / `FAIL`) without guesswork?

## 2. Output Format

Return the critique in four concise sections:
- **Blocking Gaps** (must fix before review sign-off)
- **Ambiguities & Assumptions** (questions requiring PM confirmation)
- **Ownership Matrix** (`Stage | DRI Role | SLA | Escalation Path`)
- **Cross-Functional Swimlane** (Mermaid `sequenceDiagram` or `flowchart LR`, plus editable [templates/swimlane-template.drawio](templates/swimlane-template.drawio))

## 3. Baseline Swimlane Pattern

```mermaid
flowchart LR
  subgraph User["Requester"]
    U1["Submit Request"] --> U2["Confirm High-Risk Action"]
  end
  subgraph Agent["Agent Orchestrator"]
    A1["Parse Intent & Missing Fields"] --> A2["Route to Deterministic Tool"]
  end
  subgraph Core["Deterministic Engine"]
    C1["Validate Schema & Permissions"] --> C2{"Valid?"}
    C2 -- "Yes" --> C3["Execute & Log Audit"]
    C2 -- "No" --> C4["Return Structured Error"]
  end
  U1 --> A1
  A2 --> C1
  C3 --> U2
  C4 --> A1
```
