# Product Quadrant Reference

## Task Framing Checklist

1. **User Task**: Define the concrete job to be done in one sentence.
2. **Why Agent / Automation**: Explain why deterministic rules or standard forms alone are insufficient.
3. **Explicit Non-Goals**: List at least three adjacent requests intentionally excluded from the current milestone.
4. **Acceptance Criteria**: Every criterion must be binary (`PASS` / `FAIL`) or backed by an observable metric.

## Failure-First Specification

Before specifying the happy path, define responses for:
- Missing or ambiguous required inputs (ask for confirmation; never fabricate critical parameters).
- Partial completion (show which steps succeeded and allow safe retry or cancellation).
- External tool timeout or unavailability (surface actionable fallback or human handoff).
- High-risk side effects (require explicit user confirmation before mutation).
