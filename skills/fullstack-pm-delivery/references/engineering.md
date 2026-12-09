# Engineering Quadrant Reference

## Determinism Boundary

- **Keep deterministic**: Financial calculations (`Decimal`, never binary float), access control, schema validation, deduplication, and idempotency keys.
- **Use models for**: Intent parsing, unstructured extraction, summarization, and workflow orchestration within bounded schemas.

## Code Quality Rules

1. Prefer small, single-purpose modules with zero hidden global state.
2. Validate external inputs at the boundary; fail fast with actionable error messages.
3. Separate pure domain logic from CLI/HTTP/UI adapters so core behavior is testable without mocks.
4. Keep external dependencies minimal—prefer standard library primitives for offline operators and release gates.

## Secret-Zero Hygiene

- Load runtime secrets strictly from environment variables or secret managers.
- Use 100% synthetic identifiers in tests, examples, and documentation.
