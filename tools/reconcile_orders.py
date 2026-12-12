#!/usr/bin/env python3
"""Deterministic Purchase Order vs. Reservation Sheet reconciliation CLI."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from html import escape
from pathlib import Path
import sys
from typing import Dict, List, Optional

REQUIRED_COLUMNS = ("sku", "item_name", "qty", "unit_price", "line_total")
CENT = Decimal("0.01")


@dataclass(frozen=True)
class OrderLine:
    sku: str
    item_name: str
    qty: Decimal
    unit_price: Decimal
    line_total: Decimal

    @property
    def expected_total(self) -> Decimal:
        # Two accepted operands can each carry 12 integer and 6 fractional digits.
        with localcontext() as ctx:
            ctx.prec = 40
            return (self.qty * self.unit_price).quantize(CENT, rounding=ROUND_HALF_UP)

    @property
    def has_arithmetic_error(self) -> bool:
        return self.expected_total != self.line_total.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class ReconcileRow:
    sku: str
    item_name: str
    status: str
    po_qty: Optional[str]
    res_qty: Optional[str]
    po_unit_price: Optional[str]
    res_unit_price: Optional[str]
    po_line_total: Optional[str]
    res_line_total: Optional[str]
    notes: str


def _parse_decimal(raw: str, field: str, sku: str, source: str) -> Decimal:
    try:
        value = Decimal(raw.strip())
        if not value.is_finite() or value.copy_abs() >= Decimal("1e12") or value.as_tuple().exponent < -6:
            raise ValueError(f"Out-of-range {field} on {sku} in {source}")
        if field == "line_total" and value != value.quantize(CENT):
            raise ValueError(f"Sub-cent line_total on {sku} in {source}")
        return value
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid decimal for {field!r} on SKU {sku!r} in {source}: {raw!r}") from exc


def load_sheet(path: Path, source: str) -> Dict[str, List[OrderLine]]:
    if not path.is_file():
        raise FileNotFoundError(f"{source} file not found: {path}")

    rows: Dict[str, List[OrderLine]] = {}

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        if reader.fieldnames is None:
            raise ValueError(f"{source} CSV is empty: {path}")

        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{source} CSV has repeated column names")
        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"{source} CSV missing columns {missing}: {path}")

        for line_no, raw in enumerate(reader, start=2):
            if None in raw or None in raw.values():
                raise ValueError(f"{source} CSV field count mismatch at line {line_no}")
            sku = (raw.get("sku") or "").strip()
            if not sku:
                raise ValueError(f"{source} CSV missing sku at line {line_no}")

            item_name = (raw.get("item_name") or "").strip()
            qty = _parse_decimal(raw["qty"], "qty", sku, source)
            unit_price = _parse_decimal(raw["unit_price"], "unit_price", sku, source)
            line_total = _parse_decimal(raw["line_total"], "line_total", sku, source)
            rows.setdefault(sku, []).append(OrderLine(
                sku=sku,
                item_name=item_name,
                qty=qty,
                unit_price=unit_price,
                line_total=line_total,
            ))

    return rows


def _fmt_dec(value: Optional[Decimal]) -> Optional[str]:
    if value is None:
        return None
    if value == value.to_integral_value():
        return str(value.quantize(Decimal("1")))
    return f"{value.normalize()}"


def _fmt_money(value: Optional[Decimal]) -> Optional[str]:
    if value is None:
        return None
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return str(rounded) if value == rounded else format(value, "f")


def reconcile(po_path: Path, reservation_path: Path) -> Dict[str, object]:
    po_rows = load_sheet(po_path, "PO")
    res_rows = load_sheet(reservation_path, "Reservation")

    all_skus = sorted(set(po_rows.keys()) | set(res_rows.keys()))
    results: List[ReconcileRow] = []

    counts: Dict[str, int] = {
        "MATCHED": 0,
        "QTY_MISMATCH": 0,
        "PRICE_MISMATCH": 0,
        "ARITHMETIC_ERROR": 0,
        "PO_ONLY": 0,
        "RESERVATION_ONLY": 0,
        "DUPLICATE_SKU": 0,
    }

    po_grand_total = Decimal("0.00")
    res_grand_total = Decimal("0.00")

    for sku in all_skus:
        left, right = po_rows.get(sku, []), res_rows.get(sku, [])
        if len(left) > 1 or len(right) > 1:
            counts["DUPLICATE_SKU"] += 1
            notes = [f"Hold for evidence (PO rows={len(left)}, reservation rows={len(right)})"]
            for side, group in (("PO", left), ("Reservation", right)):
                if not group:
                    notes.append(f"Missing from {side}")
                for line in sorted(group, key=lambda x: (x.item_name, x.qty, x.unit_price, x.line_total)):
                    note = f"{side} {line.item_name}: {_fmt_dec(line.qty)} x {_fmt_dec(line.unit_price)} = {_fmt_dec(line.line_total)}"
                    if line.has_arithmetic_error:
                        note += f" (math error, expected {_fmt_money(line.expected_total)})"
                    notes.append(note)
            results.append(ReconcileRow(sku, "Review required", "DUPLICATE_SKU",
                                        None, None, None, None, None, None, "; ".join(notes)))
            continue
        po = left[0] if left else None
        res = right[0] if right else None

        if po is not None:
            po_grand_total += po.line_total
        if res is not None:
            res_grand_total += res.line_total

        notes: List[str] = []
        if po is not None and po.has_arithmetic_error:
            notes.append(
                f"PO math error: {_fmt_dec(po.qty)} * {_fmt_money(po.unit_price)} = "
                f"{_fmt_money(po.expected_total)} != {_fmt_money(po.line_total)}"
            )
        if res is not None and res.has_arithmetic_error:
            notes.append(
                f"Reservation math error: {_fmt_dec(res.qty)} * {_fmt_money(res.unit_price)} = "
                f"{_fmt_money(res.expected_total)} != {_fmt_money(res.line_total)}"
            )

        if po is not None and res is None:
            status = "PO_ONLY"
            notes.append("Missing from Reservation sheet")
        elif res is not None and po is None:
            status = "RESERVATION_ONLY"
            notes.append("Missing from Purchase Order")
        else:
            assert po is not None and res is not None
            diffs: List[str] = []
            if po.item_name != res.item_name:
                diffs.append(f"Name diff ({po.item_name!r} vs {res.item_name!r})")
            if po.qty != res.qty:
                diffs.append(f"Qty diff ({_fmt_dec(po.qty)} vs {_fmt_dec(res.qty)})")
            if po.unit_price != res.unit_price:
                diffs.append(
                    f"Unit price diff ({_fmt_money(po.unit_price)} vs {_fmt_money(res.unit_price)})"
                )
            if po.line_total != res.line_total and not (
                po.has_arithmetic_error or res.has_arithmetic_error
            ):
                diffs.append(
                    f"Total diff ({_fmt_money(po.line_total)} vs {_fmt_money(res.line_total)})"
                )

            if po.has_arithmetic_error or res.has_arithmetic_error:
                status = "ARITHMETIC_ERROR"
            elif po.unit_price != res.unit_price:
                status = "PRICE_MISMATCH"
            elif po.qty != res.qty:
                status = "QTY_MISMATCH"
            elif diffs:
                status = "FIELD_DIFF"
            else:
                status = "MATCHED"

            notes.extend(diffs)

        counts[status] = counts.get(status, 0) + 1
        item_name = po.item_name if po is not None else (res.item_name if res is not None else "")
        results.append(
            ReconcileRow(
                sku=sku,
                item_name=item_name,
                status=status,
                po_qty=_fmt_dec(po.qty) if po else None,
                res_qty=_fmt_dec(res.qty) if res else None,
                po_unit_price=_fmt_money(po.unit_price) if po else None,
                res_unit_price=_fmt_money(res.unit_price) if res else None,
                po_line_total=_fmt_money(po.line_total) if po else None,
                res_line_total=_fmt_money(res.line_total) if res else None,
                notes="; ".join(notes) if notes else "OK",
            )
        )

    variance = (res_grand_total - po_grand_total).quantize(CENT, rounding=ROUND_HALF_UP)
    held = bool(counts["DUPLICATE_SKU"])
    return {
        "summary": {
            "requires_duplicate_review": held,
            "total_skus": len(all_skus),
            "matched": counts["MATCHED"],
            "discrepancies": len(all_skus) - counts["MATCHED"],
            "counts_by_status": counts,
            "po_grand_total": None if held else _fmt_money(po_grand_total),
            "reservation_grand_total": None if held else _fmt_money(res_grand_total),
            "net_variance": None if held else _fmt_money(variance),
        },
        "rows": [asdict(row) for row in results],
    }


def _cell(value: str) -> str:
    # Keep untrusted item names inside one literal table cell.
    value = escape(" ".join(value.splitlines()), quote=False)
    for char in "\\|[]*_~\x60":
        value = value.replace(char, "\\" + char)
    return value


def render_markdown(report: Dict[str, object]) -> str:
    summary = report["summary"]
    rows = report["rows"]
    assert isinstance(summary, dict) and isinstance(rows, list)

    amounts = {key: value if value is not None else "Pending duplicate review" for key, value in summary.items()}
    lines = [
        "# Order Reconciliation Report",
        "",
        f"- **Total SKUs**: {summary['total_skus']}",
        f"- **Matched**: {summary['matched']}",
        f"- **Discrepancies**: {summary['discrepancies']}",
        f"- **PO Grand Total**: {amounts['po_grand_total']}",
        f"- **Reservation Grand Total**: {amounts['reservation_grand_total']}",
        f"- **Net Variance (Reservation - PO)**: {amounts['net_variance']}",
        "",
        "| SKU | Item | Status | PO Qty | Res Qty | PO Price | Res Price | PO Total | Res Total | Notes |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            f"| {_cell(row['sku'])} | {_cell(row['item_name'])} | {row['status']} | "
            f"{row['po_qty'] or '-'} | {row['res_qty'] or '-'} | "
            f"{row['po_unit_price'] or '-'} | {row['res_unit_price'] or '-'} | "
            f"{row['po_line_total'] or '-'} | {row['res_line_total'] or '-'} | {_cell(row['notes'])} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile a Purchase Order CSV against a Reservation CSV using Decimal arithmetic."
    )
    parser.add_argument("--po", required=True, type=Path, help="Path to Purchase Order CSV")
    parser.add_argument(
        "--reservation", required=True, type=Path, help="Path to Reservation Sheet CSV"
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument("--out", type=Path, help="Optional output file path")
    args = parser.parse_args(argv)

    try:
        report = reconcile(args.po, args.reservation)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    rendered = (
        json.dumps(report, indent=2) + "\n" if args.format == "json" else render_markdown(report)
    )

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.format} report to {args.out}")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
