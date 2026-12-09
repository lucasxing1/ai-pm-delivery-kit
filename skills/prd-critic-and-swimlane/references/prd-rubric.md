# Adversarial PRD Critique Rubric

Use this rubric to challenge every draft PRD before technical design review.

## Scoring Scale (0-2 per dimension, Max 10)

| Dimension | 0 (Reject) | 1 (Needs Revision) | 2 (Ready for Build) |
|---|---|---|---|
| **1. Scope & Non-Goals** | Vague problem statement; no boundaries | Goals listed, but non-goals missing | Clear user task, explicit non-goals, and MVP cutline |
| **2. Failure Modes** | Happy path only | Generic "show error message" | Per-step timeout, invalid input, partial failure, and retry rules |
| **3. Determinism Split** | LLM performs math or direct writes unchecked | Partial validation mentioned | Strict separation of LLM orchestration and deterministic checks |
| **4. Ownership Matrix** | No owner or shared vague team ownership | Owners named for build, missing ops/on-call | Single DRI per stage: build, QA, launch gate, and incident triage |
| **5. Acceptance Criteria** | Subjective ("fast", "accurate", "friendly") | Some metrics, missing pass/fail bounds | Binary criteria, threshold targets, and synthetic test cases |

## Mandatory Challenger Questions

- What happens if an upstream service times out after step 2 of 4?
- Which step requires human confirmation, and what exact delta is displayed?
- If the model returns low confidence or an unknown intent, where does the user land?
- Which metrics prove the feature helped users without increasing support load?
