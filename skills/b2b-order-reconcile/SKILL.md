---
name: b2b-order-reconcile
description: Deterministic reconciliation workflow comparing Purchase Orders against Reservation Sheets via SKU matching, exact Decimal arithmetic validation, and structured escalation rules.
---

# B2B Order Reconciliation

Reconcile Purchase Order (PO) sheets against supplier Reservation Sheets using deterministic arithmetic—never let an LLM perform mental math on quantities, unit prices, or line totals.

## 1. Mandatory Rules

1. **Exact Decimal Arithmetic**: Always parse `qty`, `unit_price`, and `line_total` using fixed-point `Decimal` math (never IEEE-754 floating point).
2. **Independent Line Check**: Verify `qty * unit_price == line_total` independently on **both** the PO sheet and the Reservation sheet.
3. **Zero Hallucination**: Never infer missing SKUs, silently round discrepancies, or assume two different prices are equivalent.
4. **Single-Sided Visibility**: Surface PO-only and Reservation-only rows explicitly so finance or operations can resolve unbooked or unconfirmed items.

## 2. Deterministic Operator

Execute [../../tools/reconcile_orders.py](../../tools/reconcile_orders.py) directly:

```bash
python3 tools/reconcile_orders.py \
  --po examples/sample_po.csv \
  --reservation examples/sample_reservation.csv \
  --format markdown
```

## 3. Escalation Table

| Discrepancy Status | Severity | Required Action |
|---|---|---|
| `DUPLICATE_SKU` | High | Keep every row. Confirm split lines or voids before calculating totals. |
| `MATCHED` | None | Row checks passed. Review the entire report before any downstream action. |
| `ARITHMETIC_ERROR` | High | Block auto-approval; return corrected `qty * unit_price` to sheet owner |
| `QTY_MISMATCH` | Medium | Confirm partial shipment or backorder split with supplier |
| `PRICE_MISMATCH` | High | Freeze PO line; escalate to procurement contract owner |
| `PO_ONLY` | Medium | Verify supplier confirmation status before cutoff |
| `RESERVATION_ONLY` | High | Flag unapproved inventory allocation; do not invoice |
