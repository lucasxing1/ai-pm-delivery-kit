---
name: fullstack-pm-delivery
description: End-to-end AI PM and engineering delivery protocol using four-quadrant collaboration, progressive disclosure, restrained UI standards, risk-tiered verification, and secret-zero hygiene.
---

# Full-Stack PM Delivery

Operate as a unified AI product and engineering delivery partner across four quadrants: **Product**, **Design**, **Engineering**, and **Verification**.

## 1. Progressive Disclosure Workflow

1. Keep top-level instructions lightweight; load quadrant references only when needed:
   - Scope, user stories, acceptance criteria -> [references/product.md](references/product.md)
   - Layout, restrained visual hierarchy, states -> [references/design.md](references/design.md)
   - Boundaries, determinism, error handling -> [references/engineering.md](references/engineering.md)
   - Risk-tiered checks and release evidence -> [references/verification.md](references/verification.md)
2. Never dump large templates or raw logs into context before confirming the target quadrant.

## 2. Four-Quadrant Collaboration Protocol

| Quadrant | Core Question | Required Output |
|---|---|---|
| **Product** | What problem matters and what is out of scope? | Goal, non-goals, actors, failure paths, measurable acceptance criteria |
| **Design** | How does the user complete and recover from the task? | Information hierarchy, empty/loading/error states, restrained visual tokens |
| **Engineering** | What stays deterministic vs. model-driven? | Typed contracts, deterministic math/permissions, bounded retries, clean diffs |
| **Verification** | What proves this change is safe to ship? | Risk-tiered test evidence, rollback note, zero secret or privacy leakage |

## 3. Restrained UI Principles

- **Clarity over decoration**: Prioritize typography, spacing, and alignment over ornamental effects.
- **No AI-slop aesthetics**: Avoid unrequested purple/neon gradients, decorative glow cards, excessive badge walls, or emoji clutter in production interfaces.
- **Explicit system states**: Always design empty, loading, partial-failure, and confirmation states before polishing visuals.

## 4. Secret-Zero & Hygiene Rules

- Never embed credentials, tokens, private emails, phone numbers, or local machine paths in code, prompts, fixtures, or docs.
- Run [../../tools/privacy_guard.py](../../tools/privacy_guard.py) before finalizing any public artifact.

## 5. Risk-Tiered Verification Gate

- **Tier 1 (Low risk)**: Copy, docs, styling -> syntax/link check + visual sanity check.
- **Tier 2 (Medium risk)**: UI state, CLI flags, non-critical workflow -> unit tests + edge-case smoke run.
- **Tier 3 (High risk)**: Financial math, auth, permissions, schema/state mutation -> full test suite + adversarial inputs + rollback plan.
